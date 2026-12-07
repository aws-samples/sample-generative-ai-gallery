import boto3
import json
import os
import time
from typing import Dict, Any, Optional

s3_client = boto3.client('s3')
ddb_client = boto3.client('dynamodb')
BUCKET_NAME = os.environ.get('BUCKET_NAME')
DDB_AMAZON_BEDROCK_GALLERY_DISPLAY_TABLE_NAME = os.environ.get('DDB_AMAZON_BEDROCK_GALLERY_DISPLAY_TABLE_NAME')

def create_response(status_code: int, body: Dict[str, Any]) -> Dict[str, Any]:
    return {
        'statusCode': status_code,
        'body': json.dumps(body),
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*',
            'Access-Control-Allow-Headers': 'Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token',
            'Access-Control-Allow-Methods': 'OPTIONS,GET,POST'
        }
    }

def get_authenticated_username(event: Dict[str, Any]) -> Optional[str]:
    """Return the username from the Cognito claims verified by the API Gateway authorizer."""
    claims = (event.get('requestContext') or {}).get('authorizer', {}).get('claims') or {}
    return claims.get('cognito:username')

def generate_presigned_url(object_key: str) -> str:
    return s3_client.generate_presigned_url(
        'get_object',
        Params={
            'Bucket': BUCKET_NAME,
            'Key': object_key,
            'ResponseContentType': 'image/jpeg'
        },
        ExpiresIn=300
    )

def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    if event['httpMethod'] == 'OPTIONS':
        return create_response(200, {})

    if event['httpMethod'] != 'GET':
        return create_response(405, {'error': f"{event['httpMethod']} Methods are not allowed."})

    try:
        # The caller identity comes only from the verified token, never from the request.
        user_id = get_authenticated_username(event)
        if not user_id:
            return create_response(401, {'error': 'Unauthorized'})

        # The path parameter is kept for URL compatibility, but it must match the caller.
        path_parameters = event.get('pathParameters') or {}
        requested_user_id = path_parameters.get('userId')
        if requested_user_id and requested_user_id != user_id:
            return create_response(403, {'error': 'Forbidden'})

        response = ddb_client.get_item(
            TableName=DDB_AMAZON_BEDROCK_GALLERY_DISPLAY_TABLE_NAME,
            Key={
                'PK': {'S': f'#USERID#{user_id}'}
            }
        )

        item = response.get('Item')
        if not item:
            return create_response(404, {'error': 'Image not found'})

        # DynamoDB TTL deletes lazily, so enforce the retention window here as well.
        expires_at = item.get('expires_at', {}).get('N')
        if not expires_at or int(expires_at) <= int(time.time()):
            return create_response(404, {'error': 'Image not found'})

        uuid = item.get('uuid', {}).get('S')
        result_object_key = item.get('result_object_key', {}).get('S')
        theme = item.get('theme', {}).get('S')
        gender = item.get('gender', {}).get('S')
        skin = item.get('skin', {}).get('S')
        base_story = item.get('base_story', {}).get('S')
        presigned_url = generate_presigned_url(result_object_key)

        return create_response(200, {
            'imageUrl': presigned_url,
            'story': base_story,
            'theme': theme,
            'gender': gender,
            'skin': skin,
            'uuid': uuid,
            'userId': user_id
        })

    except Exception as e:
        print(f'Error: {str(e)}')
        return create_response(500, {'error': 'Internal server error'})
