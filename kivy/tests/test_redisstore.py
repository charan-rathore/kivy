"""RedisStore tests that do not need a running Redis server."""

from json import dumps
from unittest.mock import Mock

import pytest


@pytest.mark.parametrize('decode_responses', [False, True])
def test_find_returns_decoded_matching_records(monkeypatch, decode_responses):
    redis = pytest.importorskip('redis')
    from kivy.storage.redisstore import RedisStore

    encoder = redis.Redis(decode_responses=decode_responses).get_encoder()
    records = {
        'store.d.résumé': {'name': 'Ada', 'age': 30, 'note': None},
        'store.d.other': {'name': 'Ada', 'age': 31},
        'store.d.partial': {'age': 30},
    }

    def response(value):
        return value if decode_responses else encoder.encode(value)

    def hmget(key, fields):
        assert fields
        return [
            response(dumps(records[key][field])) if field in records[key] else None
            for field in fields
        ]

    def hgetall(key):
        return {
            response(field): response(dumps(value))
            for field, value in records[key].items()
        }

    client = Mock()
    client.get_encoder.return_value = encoder
    client.keys.return_value = [response(key) for key in records]
    client.exists.side_effect = records.__contains__
    client.hmget.side_effect = hmget
    client.hgetall.side_effect = hgetall
    monkeypatch.setattr(redis, 'StrictRedis', lambda **params: client)

    store = RedisStore({'decode_responses': decode_responses})
    matching = {'résumé': records['store.d.résumé']}
    assert dict(store.find(name='Ada', age=30)) == matching
    assert dict(store.find(age=30, name='Ada')) == matching
    assert dict(store.find(note=None)) == matching
    assert list(store.find(name='Grace')) == []
    assert dict(store.find()) == {
        key.removeprefix('store.d.'): entry for key, entry in records.items()
    }
    assert store.get('résumé') == matching['résumé']
