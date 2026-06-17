import json
import logging
import boto3
import time
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from boto3.dynamodb.conditions import Key

logger = logging.getLogger()

def admin(data):
    """
    Handle ADMIN operation.

    Args:
        data (dict): The parsed JSON payload containing operation and content.

    Returns:
        dict: Response with status code and body.
    """
    logger.info("Handling ADMIN operation")
    content = data.get('content', {})
    operation = content.get('operation')
    if operation == 'LIST_USERS':
        return list_users()
    elif operation == 'USER_DETAILS':
        return user_details(content.get('content', {}))
    elif operation == 'GET_ROUNDS':
        return get_rounds(content.get('content', {}))
    else:
        return {
            'statusCode': 400,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps({'error': 'Invalid admin operation'})
        }

def list_users():
    """
    List all users from the math_users table.

    Returns:
        dict: Response with status code and body containing list of users.
    """
    logger.info("Listing users")
    dynamodb = boto3.resource('dynamodb')
    table = dynamodb.Table('math_users')

    try:
        response = table.scan()
        users = []
        for item in response.get('Items', []):
            users.append({
                'name': item.get('user_name', ''),
                'id': item.get('user_id', '')
            })
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps(users)
        }
    except Exception as e:
        logger.error(f"Failed to list users: {e}")
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps({'error': 'Failed to list users'})
        }

def user_details(inner_content):
    """
    Get user details and sessions for a specific user.

    Args:
        inner_content (dict): Contains user_id.

    Returns:
        dict: Response with status code and body containing user details and sessions.
    """
    logger.info("Getting user details")
    user_id = inner_content.get('user_id')
    user_name = inner_content.get('user_name')
    if not user_id:
        return {
            'statusCode': 400,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps({'error': 'user_id is required'})
        }

    dynamodb = boto3.resource('dynamodb')
    results_table = dynamodb.Table('math_results')

    try:
        # Current time and 7 days ago (Unix timestamps)
        now = int(time.time())
        one_week_ago = now - (7 * 24 * 60 * 60)

        # Get sessions (rounds) for the user, sorted in descending order
        sessions_response = results_table.query(
            KeyConditionExpression=
                Key("user_id").eq(user_id) &
                Key("round_date").between(one_week_ago, now),
            ScanIndexForward=False  # DESC order
        )

        items = sessions_response.get('Items', [])
        logger.info(f"Items loaded from database: {items}")

        if not items:
            user = {
                'id': user_id,
                'name': user_name
            }
            sessions = []
        else:
            # Get user info from the first item (assuming consistent)
            first_item = items[0]
            user = {
                'id': first_item.get('user_id'),
                'name': first_item.get('user_name')
            }

            sessions = []
            for item in items:
                sessions.append({
                    'round_date': convert_decimals(item.get('round_date')),
                    'duration': convert_decimals(item.get('duration')),
                    'total_answers': convert_decimals(item.get('total_answers')),
                    'correct_answers': convert_decimals(item.get('correct_answers')),
                    'wrong_answers': convert_decimals(item.get('wrong_answers')),
                    'wrong_answers_list': json.loads(convert_decimals(item.get('wrong_answers_list', '[]')))
                })

        # Include in-progress session from math_session if present
        session_table = dynamodb.Table('math_session')
        in_progress_response = session_table.get_item(Key={'user_id': user_id})
        if 'Item' in in_progress_response:
            ip = in_progress_response['Item']
            sessions.append({
                'round_date': convert_decimals(ip.get('round_date')),
                'duration': convert_decimals(ip.get('duration')),
                'correct_answers': convert_decimals(ip.get('correct_answers')),
                'wrong_answers': convert_decimals(ip.get('wrong_answers')),
                'wrong_answers_list': json.loads(ip.get('wrong_answers_list', '[]')),
                'in_progress': True
            })

        user_details = {
            'user': user,
            'sessions': sessions
        }

        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps(user_details)
        }
    except Exception as e:
        logger.error(f"Failed to get user details: {e}")
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps({'error': 'Failed to get user details'})
        }

def get_rounds(inner_content):
    """
    Get the number of completed rounds today for a specific user.

    Args:
        inner_content (dict): Contains user_id and optional timezone_offset.

    Returns:
        dict: Response with status code and body containing rounds count.
    """
    logger.info("Getting today's rounds count")
    user_id = inner_content.get('user_id')
    if not user_id:
        return {
            'statusCode': 400,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps({'error': 'user_id is required'})
        }

    dynamodb = boto3.resource('dynamodb')
    results_table = dynamodb.Table('math_results')

    try:
        # Get timezone offset from client (in minutes, JS getTimezoneOffset() convention)
        # JS returns positive for west of UTC, negative for east
        timezone_offset = inner_content.get('timezone_offset', 0)

        # Create timezone object (negate offset because JS convention is opposite)
        user_tz = timezone(timedelta(minutes=-timezone_offset))

        # Get current time in user's timezone
        now_local = datetime.now(user_tz)

        # Calculate start of today in user's timezone
        start_of_today_local = datetime(now_local.year, now_local.month, now_local.day, tzinfo=user_tz)
        start_of_today_ts = int(start_of_today_local.timestamp())
        now_ts = int(datetime.now(timezone.utc).timestamp())

        # Query rounds for today
        response = results_table.query(
            KeyConditionExpression=
                Key("user_id").eq(user_id) &
                Key("round_date").between(start_of_today_ts, now_ts),
            Select='COUNT'
        )

        rounds_count = response.get('Count', 0)

        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps({'rounds': rounds_count})
        }
    except Exception as e:
        logger.error(f"Failed to get rounds count: {e}")
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps({'error': 'Failed to get rounds count'})
        }

def convert_decimals(obj):
    if isinstance(obj, list):
        return [convert_decimals(i) for i in obj]
    elif isinstance(obj, dict):
        return {k: convert_decimals(v) for k, v in obj.items()}
    elif isinstance(obj, Decimal):
        return int(obj) if obj % 1 == 0 else float(obj)
    else:
        return obj

