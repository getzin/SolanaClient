# core/encryption.py

import base64
import os
from dataclasses import dataclass

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.backends import default_backend


@dataclass
class EncryptionConfig:
    """
    Parameters for key derivation and encryption.
    Tweak only if you know what you are doing.
    """
    salt_len: int = 16
    iv_len: int = 16
    key_len: int = 32  # 256-bit AES key
    n: int = 2**14
    r: int = 8
    p: int = 1


class EncryptionHelper:
    """
    Passphrase-based AES-256-CBC encryption helper.

    - Uses Scrypt to derive a key from the user passphrase.
    - Prepends salt + IV to the encrypted payload.
    - Encodes final result as base64 for JSON storage.
    """

    def __init__(self, passphrase: str, config: EncryptionConfig | None = None):
        if not passphrase:
            raise ValueError("Passphrase cannot be empty.")
        self._passphrase = passphrase.encode("utf-8")
        self._cfg = config or EncryptionConfig()
        self._backend = default_backend()

    # -------------------------------------------------------------------------
    # Internal: key derivation
    # -------------------------------------------------------------------------
    def _derive_key(self, salt: bytes) -> bytes:
        kdf = Scrypt(
            salt=salt,
            length=self._cfg.key_len,
            n=self._cfg.n,
            r=self._cfg.r,
            p=self._cfg.p,
            backend=self._backend,
        )
        return kdf.derive(self._passphrase)

    # -------------------------------------------------------------------------
    # Encrypt
    # -------------------------------------------------------------------------
    def encrypt(self, plaintext: bytes) -> str:
        """
        Encrypt raw bytes, return base64 string with salt+iv+ciphertext.
        """
        salt = os.urandom(self._cfg.salt_len)
        iv = os.urandom(self._cfg.iv_len)
        key = self._derive_key(salt)

        padder = padding.PKCS7(128).padder()
        padded = padder.update(plaintext) + padder.finalize()

        cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=self._backend)
        encryptor = cipher.encryptor()
        ciphertext = encryptor.update(padded) + encryptor.finalize()

        blob = salt + iv + ciphertext
        return base64.b64encode(blob).decode("utf-8")

    # -------------------------------------------------------------------------
    # Decrypt
    # -------------------------------------------------------------------------
    def decrypt(self, encoded: str) -> bytes:
        """
        Decode base64 string and decrypt its salt+iv+ciphertext payload.
        """
        raw = base64.b64decode(encoded.encode("utf-8"))
        salt = raw[: self._cfg.salt_len]
        iv = raw[self._cfg.salt_len : self._cfg.salt_len + self._cfg.iv_len]
        ciphertext = raw[self._cfg.salt_len + self._cfg.iv_len :]

        key = self._derive_key(salt)
        cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=self._backend)
        decryptor = cipher.decryptor()
        padded = decryptor.update(ciphertext) + decryptor.finalize()

        unpadder = padding.PKCS7(128).unpadder()
        return unpadder.update(padded) + unpadder.finalize()
