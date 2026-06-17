import json
import logging
import boto3
from datetime import datetime

logger = logging.getLogger()

def end_round(data):
    """
    Handles the END_ROUND operation.

    Args:
        data (dict): The data from the request payload.

    Returns:
        dict: Response with status code and body.
    """
    logger.info(f"Processing END_ROUND with data: {data}")

    # Extract content from data
    content = data.get('content', {})
    user_id = content.get('user_id')
    user_name = content.get('user_name')
    start_time_str = content.get('start_time')
    duration = content.get('duration')
    total_answers = content.get('total_answers')
    correct_answers = content.get('correct_answers')
    wrong_answers = content.get('wrong_answers')
    wrong_answers_list = content.get('wrong_answers_list', [])

    # Convert start_time to Unix timestamp (long)
    try:
        start_time_dt = datetime.fromisoformat(start_time_str.replace('Z', '+00:00'))
        round_date = int(start_time_dt.timestamp())
    except ValueError as e:
        logger.error(f"Failed to parse start_time: {e}")
        return {
            'statusCode': 400,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps({'error': 'Invalid start_time format'})
        }

    # Prepare item for DynamoDB
    item = {
        'user_id': user_id,
        'user_name': user_name,
        'round_date': round_date,
        'duration': duration,
        'total_answers': total_answers,
        'correct_answers': correct_answers,
        'wrong_answers': wrong_answers,
        'wrong_answers_list': json.dumps(wrong_answers_list)
    }

    # Initialize DynamoDB client
    dynamodb = boto3.resource('dynamodb')
    table = dynamodb.Table('math_results')

    try:
        table.put_item(Item=item)
        logger.info(f"Successfully stored END_ROUND data for user {user_id}")
    except Exception as e:
        logger.error(f"Failed to store data in DynamoDB: {e}")
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps({'error': 'Failed to store data'})
        }

    session_table = dynamodb.Table('math_session')
    try:
        session_table.delete_item(Key={'user_id': user_id})
        logger.info(f"Deleted math_session record for user {user_id}")
    except Exception as e:
        logger.error(f"Failed to delete math_session record: {e}")

    return {
        'statusCode': 200,
        'headers': {
            'Content-Type': 'application/json'
        },
        'body': json.dumps({'message': 'Round ended successfully'})
    }