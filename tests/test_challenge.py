import fakeredis

from app.services.challenge import ChallengeStore


def test_challenge_can_be_created():
    store = ChallengeStore(fakeredis.FakeRedis(decode_responses=True))

    challenge = store.create("agent-1")

    assert isinstance(challenge, str)
    assert len(challenge) >= 32


def test_valid_challenge_is_consumed_once():
    store = ChallengeStore(fakeredis.FakeRedis(decode_responses=True))

    challenge = store.create("agent-1")

    assert store.consume("agent-1", challenge) is True
    assert store.consume("agent-1", challenge) is False


def test_invalid_challenge_is_rejected():
    store = ChallengeStore(fakeredis.FakeRedis(decode_responses=True))

    store.create("agent-1")

    assert store.consume("agent-1", "incorrect-challenge") is False


def test_challenges_are_agent_specific():
    store = ChallengeStore(fakeredis.FakeRedis(decode_responses=True))

    challenge = store.create("agent-1")

    assert store.consume("agent-2", challenge) is False
    assert store.consume("agent-1", challenge) is True
