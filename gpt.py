import boto3
import json
import logging
import os
import time
from botocore.exceptions import ClientError

# Setup logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Load environment variables (set these in Lambda configuration)
INSTANCE_ID = os.environ.get("INSTANCE_ID")
CONTACT_FLOW_ID = os.environ.get("CONTACT_FLOW_ID")
MAX_RETRIES = int(os.environ.get("MAX_RETRIES", "3"))  # default = 3 retries

def start_outbound_call(phone_number, source_number, attributes=None):
    client = boto3.client("connect")
    response = client.start_outbound_voice_contact(
        DestinationPhoneNumber=phone_number,
        ContactFlowId=CONTACT_FLOW_ID,
        InstanceId=INSTANCE_ID,
        SourcePhoneNumber=source_number,
        Attributes=attributes or {},
        AnswerMachineDetectionConfig={"EnableAnswerMachineDetection": True},
        TrafficType="CAMPAIGN",
    )
    return response


def lambda_handler(event, context):
    for record in event.get("Records", []):
        status_code = None
        retries = 0

        while retries <= MAX_RETRIES:
            try:
                # Parse SQS message body
                message = json.loads(record["body"])
                phone_number = message.get("PhoneNumber", "+91XXXXXXXXXX")
                source_number = message.get("SourcePhoneNumber", "+1XXXXXXXXXX")
                attributes = message.get("Attributes", {})

                # Invoke outbound call
                response = start_outbound_call(phone_number, source_number, attributes)
                status_code = response["ResponseMetadata"]["HTTPStatusCode"]

                # ✅ If call succeeded OR not 500, stop retrying
                if status_code != 500:
                    break

            except ClientError as e:
                status_code = e.response["ResponseMetadata"]["HTTPStatusCode"]
                logger.error(f"ClientError: {str(e)}", exc_info=True)

                if status_code != 500:
                    # ❌ Not a retryable error → break immediately
                    return {
                        "statusCode": status_code,
                        "body": json.dumps({"error": str(e)}),
                    }

            except Exception as e:
                logger.error(f"Other Error: {str(e)}", exc_info=True)
                return {
                    "statusCode": status_code if status_code else 500,
                    "body": json.dumps({"error": str(e)}),
                }

            # Retry only for 500
            retries += 1
            if retries <= MAX_RETRIES:
                logger.warning(f"Retrying {retries}/{MAX_RETRIES} due to 500 error...")
                time.sleep(2)  # optional backoff

        # After retry loop
        if status_code != 200:
            return {
                "statusCode": status_code,
                "body": json.dumps({"error": "Call failed after retries"}),
            }

    return {
        "statusCode": status_code,
        "body": json.dumps({"message": "Call initiated successfully"}),
    }
