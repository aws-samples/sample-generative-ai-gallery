#!/bin/bash
# Bedrock Gallery Admin deployment script
#
# Required environment variables:
#   ADMIN_BUCKET           Existing private S3 bucket for the frontend and Lambda package
#   IMAGE_BUCKET           S3 bucket that holds the generated base images
#   COGNITO_DOMAIN_PREFIX  Globally unique prefix for the Cognito sign-in domain
# Optional:
#   AWS_REGION (default us-east-1), STAGE (default prod), STACK_NAME (default bedrock-gallery-admin)
#   IMAGE_PREFIX (default images/base-image/), BASE_RESOURCE_TABLE (default ddb-amazon-bedrock-gallery-base-resource)

set -euo pipefail

: "${ADMIN_BUCKET:?set ADMIN_BUCKET}"
: "${IMAGE_BUCKET:?set IMAGE_BUCKET}"
: "${COGNITO_DOMAIN_PREFIX:?set COGNITO_DOMAIN_PREFIX}"
AWS_REGION="${AWS_REGION:-us-east-1}"
STAGE="${STAGE:-prod}"
STACK_NAME="${STACK_NAME:-bedrock-gallery-admin}"
IMAGE_PREFIX="${IMAGE_PREFIX:-images/base-image/}"
BASE_RESOURCE_TABLE="${BASE_RESOURCE_TABLE:-ddb-amazon-bedrock-gallery-base-resource}"

cd "$(dirname "$0")"
WORK_DIR="$(mktemp -d)"
trap 'rm -rf "$WORK_DIR"' EXIT

echo "📦 Packaging Lambda..."
zip -q -j "$WORK_DIR/lambda_api.zip" lambda_api.py
CODE_HASH="$(shasum -a 256 "$WORK_DIR/lambda_api.zip" | cut -c1-12)"
LAMBDA_CODE_KEY="lambda/lambda_api-${CODE_HASH}.zip"
aws s3 cp "$WORK_DIR/lambda_api.zip" "s3://${ADMIN_BUCKET}/${LAMBDA_CODE_KEY}" --region "$AWS_REGION"

echo "🔧 Deploying stack ${STACK_NAME}..."
aws cloudformation deploy \
    --region "$AWS_REGION" \
    --stack-name "$STACK_NAME" \
    --template-file template.yaml \
    --capabilities CAPABILITY_IAM CAPABILITY_AUTO_EXPAND \
    --parameter-overrides \
        Stage="$STAGE" \
        AdminBucketName="$ADMIN_BUCKET" \
        LambdaCodeKey="$LAMBDA_CODE_KEY" \
        ImageBucketName="$IMAGE_BUCKET" \
        ImagePrefix="$IMAGE_PREFIX" \
        BaseResourceTableName="$BASE_RESOURCE_TABLE" \
        CognitoDomainPrefix="$COGNITO_DOMAIN_PREFIX"

output() {
    aws cloudformation describe-stacks --region "$AWS_REGION" --stack-name "$STACK_NAME" \
        --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text
}
API_URL="$(output ApiUrl)"
CLOUDFRONT_URL="$(output CloudFrontUrl)"
DISTRIBUTION_ID="$(output CloudFrontDistributionId)"
COGNITO_DOMAIN="$(output CognitoDomain)"
CLIENT_ID="$(output UserPoolClientId)"

echo "🔧 Writing frontend configuration..."
cp -R frontend "$WORK_DIR/frontend"
sed -i.bak \
    -e "s|BASE_URL: ''|BASE_URL: '${API_URL}'|" \
    -e "s|COGNITO_DOMAIN: ''|COGNITO_DOMAIN: '${COGNITO_DOMAIN}'|" \
    -e "s|CLIENT_ID: ''|CLIENT_ID: '${CLIENT_ID}'|" \
    "$WORK_DIR/frontend/js/config.js"
rm "$WORK_DIR/frontend/js/config.js.bak"

echo "📤 Uploading frontend..."
aws s3 sync "$WORK_DIR/frontend/" "s3://${ADMIN_BUCKET}/frontend/" --delete --region "$AWS_REGION"

echo "🔄 Invalidating CloudFront cache..."
aws cloudfront create-invalidation --distribution-id "$DISTRIBUTION_ID" --paths "/*" > /dev/null

echo "🎉 Deployment completed."
echo "🌐 Admin panel: ${CLOUDFRONT_URL}"
echo "👤 Create an administrator (no self sign-up):"
echo "   aws cognito-idp admin-create-user --region ${AWS_REGION} --user-pool-id $(output UserPoolId) --username <email>"
