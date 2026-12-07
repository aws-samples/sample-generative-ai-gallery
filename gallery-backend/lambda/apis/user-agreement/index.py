import json
import boto3
import os

# DynamoDB 클라이언트 초기화
dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table(os.environ['DDB_AMAZON_BEDROCK_USER_AGREEMENT_TABLE_NAME'])

CORS_HEADERS = {
    'Access-Control-Allow-Origin': '*',
    'Access-Control-Allow-Methods': 'POST,OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type, Authorization, Content-Length, X-Requested-With'
}

def create_response(status_code, body):
    return {
        'statusCode': status_code,
        'headers': CORS_HEADERS,
        'body': json.dumps(body)
    }

def get_authenticated_username(event):
    """Return the username from the Cognito claims verified by the API Gateway authorizer."""
    claims = (event.get('requestContext') or {}).get('authorizer', {}).get('claims') or {}
    return claims.get('cognito:username')

def handler(event, context):
    try:
        # The caller identity comes only from the verified token, never from the request body.
        user_id = get_authenticated_username(event)
        if not user_id:
            return create_response(401, {'message': 'Unauthorized'})

        request_body = json.loads(event.get('body') or '{}')

        image_id = request_body.get('id')
        name = request_body.get('name')
        agree = request_body.get('agree')
        saved_at = request_body.get('savedAt')

        if not image_id or not name or agree is None or not saved_at:
            return create_response(400, {'message': 'Missing required fields'})

        params = {
            'PK': f'USERID#{user_id}#NAME#{name}',
            'savedAt': saved_at,
            'name': name,
            'agree': agree,
            'userId': user_id,
            'imageId': image_id
        }

        table.put_item(Item=params)

        return create_response(200, {'message': 'Item updated successfully'})

    except Exception as e:
        print(f'Error: {str(e)}')
        return create_response(500, {'message': 'Internal server error'})
