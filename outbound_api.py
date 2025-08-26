import boto3
import json
import logging
import os

# Setup logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Load environment variables (set these in Lambda configuration)
INSTANCE_ID = os.environ.get("INSTANCE_ID")
CONTACT_FLOW_ID = os.environ.get("CONTACT_FLOW_ID")

def start_outbound_call(client, phone_number, source_number, attributes=None):
    """
    Initiates an outbound call via Amazon Connect with proper error handling.
    Uses InstanceId and ContactFlowId from environment variables.
    """
    try:
        response = client.start_outbound_voice_contact(
            DestinationPhoneNumber=phone_number,
            ContactFlowId=CONTACT_FLOW_ID,
            InstanceId=INSTANCE_ID,
            SourcePhoneNumber=source_number,
            Attributes=attributes or {},
            AnswerMachineDetectionConfig={
                'EnableAnswerMachineDetection': True
            },
            TrafficType='CAMPAIGN'
        )

        logger.info(
            f"Call initiated successfully. ContactId: {response.get('ContactId')}"
        )
        return response

    except Exception as e:
        logger.error(f"Amazon Connect API call failed: {str(e)}", exc_info=True)
        raise   # re-raise so the handler knows it failed


def lambda_handler(event, context):
    client = boto3.client('connect')

    for record in event.get("Records", []):
        try:
            # Parse SQS message body
            message = json.loads(record["body"])

            # Extract parameters with defaults
            phone_number = message.get("PhoneNumber", "+91XXXXXXXXXX")
            source_number = message.get("SourcePhoneNumber", "+1XXXXXXXXXX")
            attributes = message.get("Attributes", {
                "Type": "WhatsApp",
                "Otp": "1237"
            })

            # Invoke outbound call
            start_outbound_call(
                client,
                phone_number,
                source_number,
                attributes
            )

        except Exception as e:
            logger.error(
                f"Failed to process messageId {record.get('messageId')}: {str(e)}",
                exc_info=True
            )

    # Always return success so SQS deletes processed messages
    return {
        "statusCode": 200,
        "body": json.dumps("Batch processed")
    }