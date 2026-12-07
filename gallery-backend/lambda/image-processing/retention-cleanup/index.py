"""Delete attendee images older than the retention window.

The privacy notice promises that generated images are deleted within 30 minutes of
creation. S3 lifecycle rules work in whole days, so this function runs on a schedule
and removes any object under the user-image prefixes that is older than
RETENTION_SECONDS. The day-granularity lifecycle rule on the bucket is a backstop.
"""
import os
from datetime import datetime, timedelta, timezone

import boto3

s3_client = boto3.client('s3')

BUCKET_NAME = os.environ['BUCKET_NAME']
RETENTION_SECONDS = int(os.environ.get('RETENTION_SECONDS', '1500'))
# Comma-separated list of prefixes that hold attendee images. Never includes base images.
USER_IMAGE_PREFIXES = [p for p in os.environ['USER_IMAGE_PREFIXES'].split(',') if p]


def lambda_handler(event, context):
    cutoff = datetime.now(timezone.utc) - timedelta(seconds=RETENTION_SECONDS)
    deleted = 0

    paginator = s3_client.get_paginator('list_objects_v2')
    for prefix in USER_IMAGE_PREFIXES:
        for page in paginator.paginate(Bucket=BUCKET_NAME, Prefix=prefix):
            expired = [
                {'Key': obj['Key']}
                for obj in page.get('Contents', [])
                if obj['LastModified'] <= cutoff
            ]
            # delete_objects accepts up to 1000 keys, which matches the list page size.
            if expired:
                response = s3_client.delete_objects(
                    Bucket=BUCKET_NAME,
                    Delete={'Objects': expired, 'Quiet': True}
                )
                errors = response.get('Errors', [])
                for error in errors:
                    print(f"Failed to delete {error.get('Key')}: {error.get('Code')}")
                deleted += len(expired) - len(errors)

    print(f'Deleted {deleted} expired objects')
    return {'deleted': deleted}
