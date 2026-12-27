import json

import pytest

from cidadolandia.keyboard import parse_input_message, split_in_pieces

LIMIT_CHARS = 20_100


def input_message(data):
    return json.dumps({"type": "input", "data": data})


@pytest.mark.parametrize(
    "data",
    ["ls\r", "\x1b[A", "\x03", "ação ñ é", "🙂", "a" * LIMIT_CHARS, "🙂" * LIMIT_CHARS],
)
def test_a_valid_input_message_gives_back_its_data(data):
    assert parse_input_message(input_message(data)) == data


@pytest.mark.parametrize(
    "text",
    [
        "isto não é json",
        "[]",
        '"input"',
        "42",
        "null",
        "{}",
        '{"type": "input"}',
        '{"data": "ls"}',
        '{"type": "input", "data": "ls", "extra": 1}',
        '{"type": "output", "data": "ls"}',
        '{"type": "open", "data": "ls"}',
        '{"type": "input", "data": 1}',
        '{"type": "input", "data": null}',
        '{"type": "input", "data": ["ls"]}',
        '{"type": "input", "data": ""}',
        '{"type": "input", "data": "a\\u0000b"}',
        '{"type": "input", "data": "\\ud800"}',
        '{"type": "input", "data": "\\udc00x"}',
    ],
)
def test_a_malformed_input_message_gives_none(text):
    assert parse_input_message(text) is None


def test_a_message_one_character_over_the_limit_gives_none():
    assert parse_input_message(input_message("a" * (LIMIT_CHARS + 1))) is None


def test_a_message_that_is_not_text_gives_none():
    assert parse_input_message(None) is None


# a mensagem pode ter até 128 mil bytes: json aninhado demais não pode derrubar a conexão
def test_a_deeply_nested_message_gives_none():
    assert parse_input_message("[" * 100_000) is None


# o limite é em bytes: o pedaço de caracteres de 3 bytes leva 2666 deles, não 2667
@pytest.mark.parametrize(
    ("character", "expected_pieces"), [("a", 3), ("ç", 5), ("€", 8), ("🙂", 10)]
)
def test_the_pieces_hold_at_most_the_limit_in_bytes_and_never_split_a_character(
    character, expected_pieces
):
    text = character * 20_000

    pieces = split_in_pieces(text)

    assert "".join(pieces) == text
    assert all(len(piece.encode()) <= 8000 for piece in pieces)
    assert len(pieces) == expected_pieces


def test_text_of_exactly_the_limit_is_one_piece():
    assert split_in_pieces("a" * 8000) == ["a" * 8000]


def test_text_one_byte_over_the_limit_is_two_pieces():
    pieces = split_in_pieces("a" * 8001)

    assert [len(piece) for piece in pieces] == [8000, 1]


def test_empty_text_has_no_pieces():
    assert split_in_pieces("") == []


def test_the_limit_can_be_given():
    assert split_in_pieces("abcdef", limit=4) == ["abcd", "ef"]
    assert split_in_pieces("aç🙂", limit=4) == ["aç", "🙂"]
