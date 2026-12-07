# Bedrock Gallery Admin Panel

A serverless admin panel for managing Bedrock-generated images with secure S3 + CloudFront deployment.

## Architecture

- **Backend**: AWS Lambda + API Gateway (Pure Python API)
- **Frontend**: Static HTML/CSS/JS hosted on S3 + CloudFront
- **Authentication**: Amazon Cognito user pool (hosted UI, authorization code flow with PKCE) and an API Gateway Cognito authorizer
- **Security**: Private S3 bucket with CloudFront Origin Access Control (OAC)

## Features

- ✅ Image gallery with pagination
- ✅ Advanced filtering (period, gender, skin tone, profession, style)
- ✅ Bulk image deletion
- ✅ Individual image management
- ✅ Responsive design
- ✅ Sign-in required for every API call
- ✅ Secure deployment (no public S3 access)
- ✅ Pure Python Lambda (no external dependencies)

## Local Development

### 1. Use Existing Flask App for Local Testing

For local development and testing, use the Flask application in the parent directory. It listens on `127.0.0.1` only and has no authentication, so do not expose it to a network.

```bash
# Navigate to the main image-generator directory
cd ../
python app.py
```

The Flask app will start at `http://localhost:5000` with the same functionality as the production admin panel.

### 2. Update Frontend Configuration for Local Testing

Update `frontend/js/config.js` to point to the local Flask server and skip sign-in:

```javascript
const API_CONFIG = {
    BASE_URL: 'http://localhost:5000',  // Local Flask server
    // ...
};

const AUTH_CONFIG = {
    // ...
    LOCAL_DEV_NO_AUTH: true  // Local Flask app only. Never deploy this value.
};
```

`LOCAL_DEV_NO_AUTH` only stops the frontend from redirecting to the sign-in page. The deployed API rejects every request without a valid token regardless of this value.

### 3. Serve Frontend Locally

```bash
cd frontend
python -m http.server 8000 --bind 127.0.0.1
```

Access the admin panel at `http://localhost:8000`

## Production Deployment

### Prerequisites

1. AWS CLI configured with appropriate permissions
2. Existing S3 bucket and DynamoDB table (from the image generator)
3. An existing private S3 bucket for the admin frontend and the Lambda package

### Deploy

```bash
ADMIN_BUCKET=<admin-bucket> \
IMAGE_BUCKET=<image-bucket> \
COGNITO_DOMAIN_PREFIX=<globally-unique-prefix> \
AWS_REGION=us-east-1 \
./deploy.sh
```

This script will:
1. Package `lambda_api.py` and upload it to the admin bucket
2. Deploy `template.yaml`: API Gateway with a Cognito authorizer, the Lambda function, the admin Cognito user pool and hosted sign-in domain, and CloudFront with OAC
3. Write the API URL and Cognito settings into the uploaded copy of `frontend/js/config.js`
4. Upload the frontend to S3 and invalidate the CloudFront cache

Optional variables: `STAGE` (default `prod`), `STACK_NAME` (default `bedrock-gallery-admin`), `IMAGE_PREFIX` (default `images/base-image/`), `BASE_RESOURCE_TABLE` (default `ddb-amazon-bedrock-gallery-base-resource`).

### Create administrator accounts

Self sign-up is disabled. Create each administrator yourself. Cognito emails them a temporary password:

```bash
aws cognito-idp admin-create-user \
    --region <region> \
    --user-pool-id <UserPoolId stack output> \
    --username <admin-email>
```

## Security Features

### Authentication and Authorization
- ✅ Every API route requires a valid ID token from the admin user pool (API Gateway Cognito authorizer)
- ✅ The Lambda function also rejects requests that carry no verified claims
- ✅ Only objects under `ImagePrefix` can be read or deleted (IAM policy and Lambda check)
- ✅ Administrator accounts are created by an operator only
- ✅ API stage throttling (10 requests/second, burst 20)

### S3 Security
- ✅ Block all public access
- ✅ Server-side encryption (AES256)
- ✅ CloudFront Origin Access Control (OAC)
- ✅ Bucket policy restricts access to CloudFront only

### API Security
- ✅ CORS limited to the CloudFront domain of the admin panel
- ✅ IAM roles with minimal permissions
- ✅ HTTPS only

### CloudFront Security
- ✅ HTTPS redirect enforced
- ✅ Proper caching policies
- ✅ Custom error pages for SPA routing

## Configuration

### Stack Parameters

| Parameter | Description |
|---|---|
| `AdminBucketName` | Private bucket for the frontend (`frontend/`) and the Lambda package (`lambda/`) |
| `ImageBucketName` | Bucket that holds the generated base images |
| `ImagePrefix` | Prefix of the base images (default `images/base-image/`) |
| `BaseResourceTableName` | DynamoDB table with the base image metadata |
| `CognitoDomainPrefix` | Prefix of the Cognito hosted sign-in domain |

The Lambda function gets `s3:GetObject`, `s3:ListBucket` and `s3:DeleteObject` on `ImageBucketName/ImagePrefix*`, and `dynamodb:Query` and `dynamodb:DeleteItem` on `BaseResourceTableName`. See `template.yaml`.

## API Endpoints

All endpoints require an `Authorization: <ID token>` header.

- `GET /api/images` - List images with filtering and pagination
- `GET /api/images/{key}` - Get image details
- `DELETE /api/images/{key}` - Delete single image
- `POST /api/images/delete-multiple` - Delete multiple images

## Cost Optimization

- CloudFront PriceClass_100 (US, Canada, Europe only)
- Caching optimized for static assets
- Lambda timeout set to 30 seconds
- Pure Python Lambda (minimal package size: 3KB)
