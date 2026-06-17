import json
import logging
from login import login
from end_round import end_round
from end_turn import end_turn
from admin import admin

# Set up logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

def lambda_handler(event, context):
    """
    AWS Lambda function handler that accepts POST requests with JSON payload.

    Args:
        event (dict): The event data from API Gateway containing the HTTP request.
        context: Lambda context object (not used in this function).

    Returns:
        dict: Response with status code and body.
    """
    logger.info(f"Lambda function invoked. Event: {event}")
    # Extract method from the event structure
    logger.info(f"Request body: {event.get('body', '')}")

    # Retrieve the request body
    body = event.get('body', '')
    logger.info(f"Request body: {body}")
    if not body:
        return {
            'statusCode': 400,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps({'error': 'No request body provided.'})
        }

    # Attempt to parse the JSON payload
    try:
        data = json.loads(body)
        logger.info(f"JSON payload parsed successfully: {data}")
    except json.JSONDecodeError:
        logger.error("Failed to parse JSON payload")
        return {
            'statusCode': 400,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps({'error': 'Invalid JSON in request body.'})
        }

    # Process the received data based on operation
    logger.info("Processing received data")
    operation = data.get('operation')
    if operation == 'LOGIN':
        response = login(data)

        logger.info(f"Successfully processed login request. Response: {response}")

        return response
    elif operation == 'END_ROUND':
        response = end_round(data)
        logger.info(f"Successfully processed END_ROUND request. Response: {response}")
        return response
    elif operation == 'END_TURN':
        response = end_turn(data)
        logger.info(f"Successfully processed END_TURN request. Response: {response}")
        return response
    elif operation == 'ADMIN':
        response = admin(data)
        logger.info(f"Successfully processed ADMIN request. Response: {response}")
        return response
    else:
        # Default response for other operations or no operation
        response_body = {
            'message': 'JSON payload received successfully.',
            'received_data': data
        }
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps(response_body)
        }

