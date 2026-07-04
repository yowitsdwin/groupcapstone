# Production Setup Guide: Capstone Group Matcher (Hybrid Cloud)
This guide details the step-by-step manual configuration of the resources required to run the Capstone Group Matcher system in a production-ready, secure, and load-resilient manner using a hybrid cloud stack (Vercel + AWS + Supabase).
---
## 🗺️ Architectural Topology  
```text
                  [ Internet Traffic ]
                           │
       ┌───────────────────┴───────────────────┐
       ▼                                       ▼
[ Vercel (Frontend SPA) ]            [ Amazon API Gateway ]
                                               │
                                               ├──► Ingress Throttling (5 req/sec/IP)
                                               │
                                               ▼ (Cognito JWT Authorization)
                                  [ AWS ECS Fargate (FastAPI Service) ]
                                               │
                                               ▼ 
                              [ Supabase (Managed PostgreSQL) ]
```
---
## 🛠️ Step-by-Step Configuration
### Step 1: Database Layer (Supabase)
Supabase provides a managed, serverless PostgreSQL database.
1. Go to [Supabase](https://supabase.com) and click **New Project**.
2. **Organization**: Select or create one.
3. **Name**: `capstone-matcher`.
4. **Database Password**: Generate a strong password and save it securely.
5. **Region**: Select a region closest to your AWS ECS deployment (e.g., `us-east-1` or `ap-southeast-1`).
6. Click **Create new project**.
7. Once provisioned, go to **Project Settings** -> **Database**.
8. Scroll down to **Connection string** -> **URI**. Copy this connection string. It will look like:
   `postgresql://postgres.[project-ref]:[password]@aws-0-[region].pooler.supabase.com:6543/postgres`
   *(Ensure you use the connection pooling port `6543` for serverless environments).*
9. **Initialize Database Schema:**
   - Go to the **SQL Editor** in the Supabase dashboard.
   - Paste the contents of `backend/app/migrations/001_initial_schema.sql` and run it.
---
### Step 2: Identity Layer (Amazon Cognito & Google Federation)
Configure Cognito to act as your Identity Provider using Google OAuth2 federation.
1. **Create User Pool:**
   - Go to **Cognito Console** -> **Create user pool**.
   - **Step 1**: Provider types: **Cognito user pool** and **Federated identity providers** (Select **Google**). Sign-in options: **Email**.
   - **Step 2**: MFA: **No MFA**.
   - **Step 3**: Self-registration: **Enabled**. Attribute verification: **Email**. Required attributes: **email**, **name**.
   - **Step 4**: Email provider: **Send email with Cognito** (testing) or SES (production).
   - **Step 5**:
     - **User pool name**: `capstone-matcher-pool`.
     - **Hosted UI**: Check **Use the Cognito Hosted UI**.
     - **Domain**: Choose **Use a Cognito domain** and pick a prefix.
     - **Initial app client**:
       - App type: **Public client** (SPA).
       - Client name: `capstone-matcher-web`.
       - Client secret: **Don't generate a client secret**.
       - Allowed callback URLs: `https://<your-vercel-domain>/auth/callback` (and `http://localhost:5173/auth/callback` for dev).
       - Allowed sign-out URLs: `https://<your-vercel-domain>` (and `http://localhost:5173` for dev).
   - **Step 6**: Review and **Create user pool**.
2. **Configure Google Federated Identity Provider:**
   - In Google Cloud Console -> **APIs & Services** -> **Credentials**:
     - Create an **OAuth Client ID** (Web application).
     - Add Authorized redirect URIs: `https://<your-cognito-domain-prefix>.auth.<region>.amazoncognito.com/oauth2/idpresponse`.
     - Copy the **Client ID** and **Client Secret**.
   - Back in Cognito Console -> Select pool -> **Sign-in experience** -> **Identity providers** -> **Google**.
   - Enter Client ID and Secret.
   - Authorized scopes: `openid email profile`.
   - Map attributes: `email` -> `email`, `name` -> `name`.
   - Click **Save**.
---
### Step 3: Container Registry (Amazon ECR)
Store your Docker container image for AWS ECS.
1. Go to **ECR Console** -> **Repositories** -> **Create repository**.
2. **Visibility**: **Private**.
3. **Repository name**: `capstone-matcher-api`.
4. Click **Create repository**.
5. Select the repository -> **View push commands**. Follow the instructions to tag and push:
   ```bash
   aws ecr get-login-password --region <region> | docker login --username AWS --password-stdin <account-id>.dkr.ecr.<region>.amazonaws.com
   cd backend
   docker build -t capstone-matcher-api .
   docker tag capstone-matcher-api:latest <account-id>.dkr.ecr.<region>.amazonaws.com/capstone-matcher-api:latest
   docker push <account-id>.dkr.ecr.<region>.amazonaws.com/capstone-matcher-api:latest
   ```
---
### Step 4: Compute Layer (AWS ECS Fargate)
Deploy the stateless container.
1. **Create an ECS Cluster:**
   - Go to **ECS Console** -> **Clusters** -> **Create cluster**.
   - **Cluster name**: `capstone-cluster`.
   - **Infrastructure**: AWS Fargate (serverless).
   - Click **Create**.
2. **Create Task Definition:**
   - Go to **Task definitions** -> **Create new task definition**.
   - **Task definition family**: `capstone-api-task`.
   - **Launch type**: AWS Fargate.
   - **OS/Architecture**: Linux/X86_64 (or ARM64 if built on Apple Silicon).
   - **Task size**: 1 vCPU, 2 GB Memory.
   - **Container - 1**:
     - Name: `capstone-api`.
     - Image URI: `<account-id>.dkr.ecr.<region>.amazonaws.com/capstone-matcher-api:latest`.
     - Port mappings: `8000` (TCP).
     - **Environment variables**:
       - `DATABASE_URL` = `<supabase-connection-uri>`
       - `COGNITO_REGION` = `<aws-region>`
       - `COGNITO_USER_POOL_ID` = `<cognito-user-pool-id>`
       - `COGNITO_APP_CLIENT_ID` = `<cognito-app-client-id>`
       - `ENVIRONMENT` = `production`
       - `CORS_ORIGINS` = `https://<your-vercel-domain>`
   - Click **Create**.
3. **Create ECS Service:**
   - Go to Clusters -> `capstone-cluster` -> **Services** -> **Create**.
   - Compute options: **Launch type** (Fargate).
   - Deployment configuration -> Service name: `capstone-api-service`. Desired tasks: `2`.
   - Networking: Select your default VPC and subnets. Create a new security group allowing inbound TCP 8000 from anywhere (or restricted to API Gateway VPC Link if using private integration). Assign a public IP so Fargate can pull the ECR image and connect to Supabase.
   - Load Balancing: (Optional) Attach an Application Load Balancer (ALB) if you want to route API Gateway via VPC Link, or use AWS Cloud Map for service discovery.
   - Click **Create**.
---
### Step 5: Edge Layer (Amazon API Gateway)
Create the entry point, handle JWT authorization, and enforce rate limits.
1. Go to **API Gateway Console** -> **Create API** -> **HTTP API** -> **Build**.
2. **Integrations**:
   - Add integration: **HTTP** (or **VPC Link** if you placed an ALB in front of ECS).
   - URL: Enter the URL of your ECS ALB or the public IPs of your ECS tasks (ALB is highly recommended for production).
3. **Configure routes**:
   - Route 1: `ANY /health`
   - Route 2: `ANY /api/v1/{proxy+}`
4. **Configure Stages**: Stage name: `$default`. Click **Create**.
5. **Configure JWT Authorizer:**
   - Go to **Authorization** -> Select `/api/v1/{proxy+}`.
   - Click **Create and attach authorizer**. Type: **JWT**.
   - Name: `cognito-jwt-authorizer`.
   - Identity source: `$request.header.Authorization`.
   - Issuer URL: `https://cognito-idp.<your-region>.amazonaws.com/<your-user-pool-id>`.
   - Audience: Your Cognito App Client ID.
   - Click **Create and attach**. *(Leave `/health` unauthorized)*.
6. **Configure Ingress Throttling (Rate Limiter):**
   - Go to **Stages** -> Select `$default` -> **Edit**.
   - Under **Route-level throttling**: Enable detailed metrics.
   - **Rate limit**: `5` (req/sec). **Burst limit**: `5`. Click **Save**.
---
### Step 6: Frontend Hosting (Vercel)
Deploy the SvelteKit SPA quickly and securely globally.
1. Push your local `frontend` directory (along with the rest of the project) to a GitHub repository.
2. Log into [Vercel](https://vercel.com) and click **Add New Project**.
3. Import your GitHub repository.
4. **Configure Project**:
   - **Framework Preset**: SvelteKit.
   - **Root Directory**: `frontend`.
   - **Build Command**: `npm run build`.
   - **Output Directory**: `.svelte-kit` (Vercel auto-detects this).
5. **Environment Variables**:
   - If your SvelteKit app uses absolute URLs for the API, add `PUBLIC_API_BASE_URL` = `https://<your-api-gateway-id>.execute-api.<region>.amazonaws.com`.
6. Click **Deploy**. Vercel will automatically build the site, distribute it across their global Edge Network, and set up SSL and SPA routing.
---
### Step 7: DNS Routing (Route 53) - Optional
If using a custom domain (e.g., `yourdomain.com`):
1. **Frontend (Vercel)**:
   - In Vercel Project Settings -> Domains -> Add `yourdomain.com`.
   - Vercel will provide CNAME or A records. Add these to your Route 53 Hosted Zone.
2. **Backend (API Gateway)**:
   - Request an SSL certificate for `api.yourdomain.com` in AWS Certificate Manager (ACM).
   - In API Gateway -> **Custom domain names** -> Create `api.yourdomain.com` and attach the ACM certificate.
   - Map it to your API and `$default` stage.
   - In Route 53, create an A Record for `api.yourdomain.com` as an Alias to the API Gateway custom domain.
---
## 🔒 Production Security Verification Checklist
- [ ] **Database Connection:** Ensure your backend uses the Supabase connection pooling port (`6543`) to prevent connection exhaustion.
- [ ] **Rate Limiting:** Hit `https://api.yourdomain.com/health` using `curl` multiple times in 1 second. Confirm you get `429 Too Many Requests` on the 6th attempt.
- [ ] **Authorization Lock:** Fetch `/api/v1/lobbies` without an `Authorization` header. Confirm you receive a `401 Unauthorized` response.
- [ ] **Error Path Masking:** Ensure all stack traces (FastAPI `debug=False`) are disabled in production to protect interior system metrics.
