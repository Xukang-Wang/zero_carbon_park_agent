"""Small OpenAI-compatible transport. No secrets or raw provider errors reach the UI."""
import json
import os
from pathlib import Path
from urllib.parse import urlparse
import httpx
from dotenv import load_dotenv


def settings():
    load_dotenv(Path(__file__).resolve().parents[2] / '.env', override=False)
    prefix = 'ZERO_CARBON_PARK_AGENT_LLM_'
    return {key: os.getenv(prefix + name, default) for key, name, default in (
        ('key', 'API_KEY', ''), ('url', 'BASE_URL', 'https://api.deepseek.com/v1'), ('model', 'MODEL', 'deepseek-chat'))}


def public_config():
    config = settings()
    try:
        parsed = urlparse(config['url'])
        host = parsed.hostname
        valid = bool(host and not parsed.username and not parsed.password and not parsed.query and not parsed.fragment)
    except ValueError:
        host, valid = None, False
    local = host in ('localhost', '127.0.0.1', '::1')
    valid = valid and (parsed.scheme == 'https' or (local and parsed.scheme == 'http'))
    return {'configured': bool(valid and config['model'] and (local or config['key'] not in ('', 'your-api-key-here'))),
            'model': config['model'], 'local_endpoint': local,
            'destination': host or '配置无效', 'protocol': 'chat-completions-json'}


def ask(system, payload, timeout=60, connect_timeout=10):
    config = settings()
    if not public_config()['configured']:
        raise ValueError('模型尚未配置，请配置 .env 或选择本地规则模式')
    parsed = urlparse(config['url'])
    if parsed.scheme not in ('http', 'https') or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError('模型地址配置无效')
    try:
        with httpx.Client(timeout=httpx.Timeout(timeout, connect=connect_timeout), follow_redirects=False, trust_env=False) as client:
            response = client.post(config['url'].rstrip('/') + '/chat/completions',
                headers={'Authorization': 'Bearer ' + (config['key'] or 'local')},
                json={'model': config['model'], 'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': json.dumps(payload, ensure_ascii=False)}],
                      'temperature': .2, 'max_tokens': 1800, 'response_format': {'type': 'json_object'}})
            response.raise_for_status()
            content = response.json()['choices'][0]['message']['content']
            if not isinstance(content, str) or len(content) > 20000:
                raise ValueError('模型输出为空或超长')
            return json.loads(content)
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        reason = {400: '请求或模型参数不兼容', 401: '鉴权失败，请在本机 .env 核对 API Key',
                  402: '模型账户余额或额度不足', 403: '模型服务拒绝访问',
                  404: '接口地址或模型不存在', 429: '模型服务限流或配额不足'}.get(status, '模型服务暂时不可用')
        raise ValueError(f'模型服务 HTTP {status}：{reason}；未切换为模拟回答') from exc
    except httpx.TimeoutException as exc:
        raise ValueError('模型服务响应超时，请稍后重试；未切换为模拟回答') from exc
    except httpx.RequestError as exc:
        raise ValueError('无法连接模型服务，请检查本机网络和服务地址；未切换为模拟回答') from exc
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise ValueError('模型返回的 JSON 格式无效或内容不完整；未切换为模拟回答') from exc
