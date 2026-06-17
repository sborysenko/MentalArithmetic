import json
import logging
import boto3

logger = logging.getLogger()

def end_turn(data):
    logger.info(f"Processing END_TURN with data: {data}")

    content = data.get('content', {})
    user_id = content.get('user_id')

    if not user_id:
        return {
            'statusCode': 400,
            'headers': {'Content-Type': 'application/json'},
            'body': json.dumps({'error': 'user_id not provided'})
        }

    item = {
        'user_id': user_id,
        'round_date': content.get('round_date'),
        'correct_answers': content.get('correct_answers', 0),
        'duration': content.get('duration', 0),
        'wrong_answers': content.get('wrong_answers', 0),
        'wrong_answers_list': json.dumps(content.get('wrong_answers_list', []))
    }

    dynamodb = boto3.resource('dynamodb')
    table = dynamodb.Table('math_session')

    try:
        table.put_item(Item=item)
        logger.info(f"END_TURN stored for user {user_id}")
    except Exception as e:
        logger.error(f"Failed to store END_TURN data: {e}")
        return {
            'statusCode': 500,
            'headers': {'Content-Type': 'application/json'},
            'body': json.dumps({'error': 'Failed to store session data'})
        }

    return {
        'statusCode': 200,
        'headers': {'Content-Type': 'application/json'},
        'body': json.dumps({'message': 'Turn saved successfully'})
    }
