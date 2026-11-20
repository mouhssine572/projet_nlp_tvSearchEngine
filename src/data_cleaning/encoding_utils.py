from charset_normalizer import detect


def detect_encoding(file_path):
    """
    Detects the encoding of the file located at file_path.
    """
    with open(file_path, 'rb') as f:
        result = detect(f.read())
    return result['encoding']
