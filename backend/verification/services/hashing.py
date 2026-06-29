import hashlib


def sha256_file(file_obj) -> str:
    digest = hashlib.sha256()
    file_obj.seek(0)
    for chunk in iter(lambda: file_obj.read(1024 * 1024), b""):
        digest.update(chunk)
    file_obj.seek(0)
    return digest.hexdigest()

