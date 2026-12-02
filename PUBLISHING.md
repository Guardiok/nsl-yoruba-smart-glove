# Publish this prepared project

## Status

This package is prepared for a **public** repository named **`nsl-yoruba-smart-glove`**. It has not been uploaded to an account or created remotely by the assistant. An authenticated GitHub publishing route was unavailable in this session.

The project report, enrolment/officials' details, large raw dataset, old firmware image, cache/editor history and subscription-marked SDK are not part of the public payload. Full usage/build instructions and an exact SDK importer are included.

## Before publishing

1. Review `README.md`, `LICENSING.md` and `THIRD_PARTY_NOTICES.md`.
2. Do not force-add `lib/NSL_GLOVE_IMU_inferencing` or a compiled firmware containing that export without resolving redistribution rights. Its absence from public history is intentional.
3. No general project reuse licence has been selected. Add a licence only if you have authority to license the relevant original assets, keeping all third-party/data/font exceptions. Public does not automatically mean open source.
4. Review the public payload and exclude any additional local credentials/configuration you may have added. Do not paste tokens into commands committed to the repository or into chat.

## Option A — GitHub CLI on your computer

Install/authenticate the GitHub CLI using its normal local browser login. From the extracted repository root, check whether a Git repository already exists:

```sh
git status
```

If the source ZIP has no `.git` directory, initialise it and create the first commit:

```sh
git init -b main
git add .
git diff --cached --stat
git commit -m "Prepare smart-glove firmware and technical resources"
```

Use your own configured Git name/email. Do not substitute the assistant's or invent a project owner's email.

After reviewing the staged/committed files:

```sh
gh auth login
gh repo create nsl-yoruba-smart-glove --public --source=. --remote=origin --push
```

For an organisation, supply `ORGANISATION/nsl-yoruba-smart-glove` instead. If `origin` already exists, inspect it first with `git remote -v`; do not overwrite a remote blindly. The above is a command for **your authenticated computer**, not evidence that a remote already exists.

## Option B — Website + Git

1. While signed in, create a new public repository named `nsl-yoruba-smart-glove`. For an existing local history, leave the website's initial README/licence/.gitignore options unchecked.
2. Run the initialise/add/commit commands above if needed.
3. Copy the **actual** repository URL shown on your new repository page. Add it as `origin` and push:

```sh
git remote add origin YOUR_ACTUAL_REPOSITORY_URL
git push -u origin main
```

`YOUR_ACTUAL_REPOSITORY_URL` is explanatory text, not a working URL. Use the link you obtained; no account/owner was guessed in this package.

## After pushing

- Confirm the repository is Public and the README/diagram/relative links render.
- Inspect Actions → **Public resource and host checks**. The included workflow performs checks after you push; no hosted result is claimed in advance.
- Confirm no report, credentials, raw dataset, SDK or `.pio` cache appears in the file browser/history.
- Add a concise description such as “ESP32 manual-capture smart-glove prototype with ASL-derived36-class inference and mapped Yorùbá text/audio.”
- Optional topics: `esp32`, `smart-glove`, `sign-language`, `yoruba`, `embedded-ml`, `platformio`, `mpu6050`.

Keep the original model archive privately available for authorised local builds until public redistribution is cleared. The linked public dataset and included reconstruction scripts cover the data side without uploading the87 MB archive.
