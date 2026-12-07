from aws_cdk import (
    Stack,
    Duration,
    aws_s3 as s3,
    RemovalPolicy,
)
from constructs import Construct

class S3Bucket(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        self.s3_base_bucket_name = self.node.try_get_context("s3_base_bucket_name")
        user_image_prefixes = [
            self.node.try_get_context("s3_face_images_path"),
            self.node.try_get_context("s3_face_cropped_images_path"),
            self.node.try_get_context("s3_face_swapped_images_path"),
            self.node.try_get_context("s3_result_images_path"),
        ]

        self.s3_base_bucket = s3.Bucket(self, "AmazonBedrockGalleryBaseBucket",
            bucket_name=self.s3_base_bucket_name,
            removal_policy=RemovalPolicy.RETAIN,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            enforce_ssl=True,
            # Backstop for the 30-minute retention job (stacks/retention.py): lifecycle
            # rules work in whole days, so anything the job misses is gone within a day.
            lifecycle_rules=[
                s3.LifecycleRule(
                    id=f"ExpireUserImages{index}",
                    prefix=prefix,
                    expiration=Duration.days(1),
                    abort_incomplete_multipart_upload_after=Duration.days(1),
                )
                for index, prefix in enumerate(user_image_prefixes)
                if prefix
            ],
        )
        self.s3_base_bucket.add_cors_rule(
            allowed_methods=[s3.HttpMethods.GET, s3.HttpMethods.PUT, s3.HttpMethods.POST],
            allowed_origins=["*"],
            allowed_headers=["*"],
            max_age=3000
        )