from aws_cdk import Duration

# The privacy notice promises that generated images are deleted within 30 minutes of
# creation. Images are kept for RETENTION_SECONDS and the cleanup job runs every
# CLEANUP_INTERVAL, so every object is gone within RETENTION_SECONDS + CLEANUP_INTERVAL.
CLEANUP_INTERVAL = Duration.minutes(5)
RETENTION_SECONDS = 25 * 60
