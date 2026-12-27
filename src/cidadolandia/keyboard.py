import json

# 20.000 caracteres colados mais as marcas de colagem protegida que o terminal acrescenta
MAX_MESSAGE_CHARS = 20_100
# o tmux recusa um comando com mais de uns 16 mil bytes: cada envio leva no máximo isto
PIECE_BYTES = 8_000
MAX_PENDING_CHARS = 200_000
VALIDATION_SECONDS = 1

INPUT_FIELDS = {"type", "data"}


# devolve o texto da mensagem `input` do navegador, ou nada se ela não tem a forma esperada
def parse_input_message(text):
    if not isinstance(text, str):
        return None
    try:
        fields = json.loads(text)
    except (ValueError, RecursionError):
        return None
    if not isinstance(fields, dict) or set(fields) != INPUT_FIELDS or fields["type"] != "input":
        return None
    data = fields["data"]
    if not isinstance(data, str) or not data or len(data) > MAX_MESSAGE_CHARS or "\x00" in data:
        return None
    try:
        data.encode()
    except UnicodeEncodeError:
        return None
    return data


# cada pedaço cabe no limite em bytes e termina entre dois caracteres, nunca no meio de um
def split_in_pieces(text, limit=PIECE_BYTES):
    pieces, piece, piece_bytes = [], [], 0
    for character in text:
        size = len(character.encode())
        if piece_bytes + size > limit:
            pieces.append("".join(piece))
            piece, piece_bytes = [], 0
        piece.append(character)
        piece_bytes += size
    if piece:
        pieces.append("".join(piece))
    return pieces
