import boto3
import json
import logging
import os
import time
from botocore.exceptions import ClientError

# Setup logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Load environment variables
INSTANCE_ID = os.environ.get("INSTANCE_ID")
CONTACT_FLOW_ID = os.environ.get("CONTACT_FLOW_ID")
MAX_RETRIES = int(os.environ.get("MAX_RETRIES", "2"))  # default 2 retries

def start_outbound_call(client, phone_number, source_number, attributes=None):
    """
    Initiates an outbound call via Amazon Connect.
    """
    response = client.start_outbound_voice_contact(
        DestinationPhoneNumber=phone_number,
        ContactFlowId=CONTACT_FLOW_ID,
        InstanceId=INSTANCE_ID,
        SourcePhoneNumber=source_number,
        Attributes=attributes or {},
        AnswerMachineDetectionConfig={'EnableAnswerMachineDetection': True},
        TrafficType='CAMPAIGN'
    )

    status_code = response["ResponseMetadata"]["HTTPStatusCode"]
    logger.info(f"Call initiated. StatusCode: {status_code}")
    return response

def lambda_handler(event, context):
    client = boto3.client('connect')

    for record in event.get("Records", []):
        status_code = None
        retries = 0

        try:
            message = json.loads(record["body"])
            phone_number = message.get("PhoneNumber", "+91XXXXXXXXXX")
            source_number = message.get("SourcePhoneNumber", "+1XXXXXXXXXX")
            attributes = message.get("Attributes", {})

            while retries <= MAX_RETRIES:
                try:
                    response = start_outbound_call(client, phone_number, source_number, attributes)
                    status_code = response["ResponseMetadata"]["HTTPStatusCode"]

                    if status_code == 500:
                        retries += 1
                        logger.warning(f"Retry {retries}/{MAX_RETRIES} due to 500 response")
                        time.sleep(2)
                    else:
                        break  # success or non-retryable status, exit retry loop

                except ClientError as e:
                    status_code = e.response["ResponseMetadata"]["HTTPStatusCode"]
                    logger.error(f"ClientError with status code {status_code}: {str(e)}", exc_info=True)

                    if status_code == 500:
                        retries += 1
                        logger.warning(f"Retry {retries}/{MAX_RETRIES} due to ClientError 500")
                        time.sleep(2)
                    else:
                        # Not retryable error, raise to be handled below
                        raise

                except Exception as e:
                    logger.error(f"Unexpected exception: {str(e)}", exc_info=True)
                    raise

        except Exception as e:
            return {
                'statusCode': status_code if status_code else 500,
                'body': json.dumps({'error': str(e)})
            }

        if status_code != 200:
            return {
                'statusCode': status_code if status_code else 500,
                'body': json.dumps({'error': 'Call failed after retries'})
            }

    return {
        "statusCode": 200,
        "body": json.dumps({'message': 'Call initiated successfully'})
    }
