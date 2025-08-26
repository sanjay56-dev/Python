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

def start_outbound_call( phone_number, source_number, attributes=None):
    """
    Initiates an outbound call via Amazon Connect with proper error handling.
    Uses InstanceId and ContactFlowId from environment variables.
    """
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

    status_code = response["ResponseMetadata"]["HTTPStatusCode"]
    logger.info(
        f"Call initiated. StatusCode: {status_code}"
    )
    return response
except Exception as e:
            logger.error(f"Call failed: {str(e)}", exc_info=True)
            raise


def lambda_handler(event, context):
    client = boto3.client('connect')
    results = []  # collect status codes for all messages

    for record in event.get("Records", []):
        try:
            # Parse SQS message body
            message = json.loads(record["body"])
            phone_number = message.get("PhoneNumber", "+91XXXXXXXXXX")
            source_number = message.get("SourcePhoneNumber", "+1XXXXXXXXXX")
            attributes = message.get("Attributes", {})

            # Invoke outbound call
            response = start_outbound_call(phone_number, source_number, attributes)
            status_code = response["ResponseMetadata"]["HTTPStatusCode"]

        except Exception as e:
            return{
                 'statusCode': status_code,
                 'body':json.dumps({
                      'error': str(e)
            })
            }
            
    return {
        "statusCode": status_code,
        "body": json.dumps({
             'message': 'call initiated successfully'
        })
    }
