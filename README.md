# SecureShare

A small Flask app for sharing files. You upload a file, it is stored encrypted, and you get a link that downloads it again. I built it during the Future Interns cyber security track.

## How it protects a file

- Each file is encrypted with Fernet (AES-128-CBC with an HMAC), so a changed file is noticed and refused.
- The file name is encrypted together with the content.
- On disk the file has a random name of 24 bytes. That name is also the link, so it cannot be guessed, and names like `../../app.py` cannot leave the folder.
- Decryption happens in memory. The readable file is never written to the disk.

## What it does not protect against

- The server has the key, so whoever controls the server can read the files. End-to-end encryption in the browser would fix that.
- Anyone who has the link can download the file. There are no accounts and links do not expire yet.
- It speaks plain HTTP. Put it behind HTTPS before using it outside your own computer.

## Run it

```bash
pip install -r requirements.txt
python generate_key.py   # once, makes key.key
python app.py            # http://localhost:5000
python -m unittest       # the tests
```

Keep `key.key` private and keep a copy. Without it no file can be opened again.
