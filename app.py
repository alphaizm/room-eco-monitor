import os
import json
import logging
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_PATH = os.path.join(BASE_DIR, 'app_error.log')

logger = logging.getLogger('room_eco_monitor')
logger.setLevel(logging.INFO)
logger.propagate = False
if not any(getattr(handler, 'baseFilename', None) == os.path.abspath(LOG_PATH) for handler in logger.handlers):
    try:
        log_handler = logging.FileHandler(LOG_PATH, encoding='utf-8')
    except OSError:
        log_handler = logging.StreamHandler()
        log_handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(message)s'))
        logger.addHandler(log_handler)
        logger.exception('Could not open error log file: %s', LOG_PATH)
    else:
        log_handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(message)s'))
        logger.addHandler(log_handler)

logger.info('WSGI application loaded; error log path=%s', LOG_PATH)

def application(environ, start_response):
    logger.info(
        'Request received: method=%r path=%r remote_addr=%r',
        environ.get('REQUEST_METHOD'),
        environ.get('PATH_INFO'),
        environ.get('REMOTE_ADDR')
    )

    if environ.get('REQUEST_METHOD') == 'POST':
        body = b''
        try:
            length = int(environ.get('CONTENT_LENGTH', 0))
            body = environ['wsgi.input'].read(length)

            payload = json.loads(body.decode('utf-8'))
            timestamp = datetime.strptime(payload['timestamp'], '%Y-%m-%d %H:%M')
            save_path = os.path.join(BASE_DIR, 'data_' + timestamp.strftime('%Y%m%d') + '.json')

            if os.path.exists(save_path):
                with open(save_path, 'r', encoding='utf-8') as f:
                    records = json.load(f)
                if not isinstance(records, list):
                    raise ValueError('Daily data file must contain a JSON array')
            else:
                records = []

            records.append(payload)
            with open(save_path, 'w', encoding='utf-8') as f:
                json.dump(records, f, ensure_ascii=False, indent=4)
                
            start_response('200 OK', [('Content-Type', 'text/plain; charset=utf-8')])
            return [b'OK']
        except Exception:
            logger.exception(
                'POST failed: remote_addr=%r content_length=%r request_body=%r',
                environ.get('REMOTE_ADDR'),
                environ.get('CONTENT_LENGTH'),
                body.decode('utf-8', errors='replace')
            )
            start_response('500 Internal Server Error', [('Content-Type', 'text/plain; charset=utf-8')])
            return [b'Internal Server Error']

    # ブラウザからGETでアクセスしたときの動作確認用メッセージ
    start_response('200 OK', [('Content-Type', 'text/plain; charset=utf-8')])
    return [b'RoomEcoMonitorReceiver is running!']