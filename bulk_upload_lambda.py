import json
import boto3
import os
import logging

# Setup logging
LOG_LEVEL = os.environ.get("LOG_LEVEL", logging.INFO)
root_logger = logging.getLogger()
root_logger.setLevel(LOG_LEVEL)
log = logging.getLogger(__name__)

def lambda_handler(event, context):
    region = os.environ.get("REGION")
    s3_client = boto3.client("s3")
    ddb_client = boto3.resource("dynamodb", region_name=region)

    bucket_name = os.environ.get("FILENAME")
    file_name = os.environ.get("FILENAME")
    table_name = os.environ.get("TABLENAME")

    log.info(f"Bucket Name: {bucket_name}")
    log.info(f"File Name: {file_name}")
    log.info(f"Table Name: {table_name}")

    # Read file from S3
    file_content = s3_client.get_object(Bucket=bucket_name,Key=file_name)
    records = file_content["Body"].read().decode("utf-8").split("\n")
    log.info(f"Total Records Found: {len(records)}")

    try:
        i = 0
        for record in records:
            table = ddb_client.Table(table_name)
            record = record.split(",")

            response = table.put_item(
                Item={
                    'proposition': record[0].strip(),
                    'identification': record[1].strip(),
                    'breakoutDescription': record[2].strip(),
                    'breakoutPoint': record[3].strip(),
                    'breakoutQueueName': record[5].strip(),
                    'transcription': record[6].strip(),
                    'breakStatement': record[7].strip(),
                    'destination': record[9].strip(),
                    'destinationType': record[10].strip(),
                    'fulfillmentType': record[11].strip(),
                    'idvfFlag': record[12].strip(),
                    'outOfHoursService': record[17].strip() if 18 < len(record) else '',
                    'phoneNumber': record[18].strip(),
                    'intentSpecificMessage': record[19].strip(),
                    'journey': record[15].strip(),
                    'pushNotification': record[16].strip(),
                    'intentProposition': record[14].strip(),
                    'secondaryFulfillmentFlowArn': record[20].strip() if 20 < len(record) else '',
                    'secondaryFulfillmentType': record[21].strip() if 21 < len(record) else '',
                }
            )
            i += 1

    except Exception as e:
        log.error(f"Error inserting records: {str(e)}")
        raise e

    log.info(f"Number of records inserted: {i}")
    return {
        "statusCode": 200,
        "body": json.dumps("All the items are Added!")
    }
