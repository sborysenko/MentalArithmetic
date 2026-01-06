import json
import logging
import boto3
import uuid

logger = logging.getLogger()

def login(data):
    """
    Handle LOGIN operation.

    Args:
        data (dict): The parsed JSON payload containing operation and content.

    Returns:
        dict: Response with status code and body.
    """
    logger.info("Handling LOGIN operation")
    user_name = data.get('content', {})
    if not user_name:
        return {
            'statusCode': 400,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps({'error': 'Username not provided'})
        }

    dynamodb = boto3.resource('dynamodb')
    table = dynamodb.Table('math_users')

    response = table.get_item(Key={'user_name': user_name})
    if 'Item' in response:
        user_id = response['Item']['user_id']
    else:
        user_id = str(uuid.uuid4())
        table.put_item(Item={'user_name': user_name, 'user_id': user_id})

    response_body = {
        'name': user_name,
        'id': user_id
    }
    return {
        'statusCode': 200,
        'headers': {
            'Content-Type': 'application/json'
        },
        'body': json.dumps(response_body)
    }