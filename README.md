# Instagram Follower Analyzer

Find the Instagram accounts you follow that do not follow you back—without giving
your password to a third-party app. The analyzer reads the ZIP file Instagram
provides and writes the usernames to a text file. Your export is processed locally.

## 1. Request your Instagram export

Instagram now handles data downloads in **Accounts Center**. The previous direct
download page and **Some of your information** screen are no longer used.

Start from either location:

- **Instagram mobile app:** Profile → menu (☰) → **Accounts Center**
- **Instagram website:** **More** → **Settings** → **Accounts Center**

Then:

1. Select **Your information and permissions**.
2. Select **Export your information**.
3. Select **Create export**.
4. Select the Instagram profile you want to analyze, then select **Next**.
5. Select **Export to device**.
6. Choose the specific information to export and select
   **Followers and following**. Selecting all information also works but produces
   a much larger download.
7. Set the date range to **All time** and the format to **JSON**.
8. Select **Start export**. Download the ZIP when Instagram tells you it is ready.

Meta's current instructions are available in the
[Instagram Help Center](https://www.facebook.com/help/instagram/181231772500920).
Meta may change button names slightly between the mobile app and website.

> Keep the ZIP private. It can contain personal account information. You never
> need to share your Instagram password or ZIP with this project.

## 2. Run the analyzer

Requirements: Python 3.9 or newer. No third-party packages are needed.

Download or clone this repository, open a terminal in its folder, and run:

```bash
python3 compare_followers.py
```

Paste or type the full path to the downloaded ZIP when prompted. You can also pass
the path directly:

```bash
python3 compare_followers.py "/Users/yourname/Downloads/instagram-export.zip"
```

The analyzer creates `not_following_back.txt` in the current folder. To choose a
different output location:

```bash
python3 compare_followers.py instagram-export.zip --output results.txt
```

The ZIP is read directly and is not permanently extracted. The analyzer supports
exports containing multiple files such as `followers_1.json`,
`followers_2.json`, and so on.

## Troubleshooting

- **Could not find `followers_*.json` or `following.json`:** Request a new export,
  include **Followers and following**, and choose **JSON**, not HTML.
- **Results look out of date:** Exports are snapshots. Request a new **All time**
  export after recent follow/unfollow changes have had time to appear.
- **`python3` is not found:** Install a current version from
  [python.org](https://www.python.org/downloads/).
- **The output is empty:** Everyone you follow in that export also follows you
  back, or the export contains no following entries.

## Run the tests

```bash
python3 -m unittest discover -s tests -v
```

This project is not affiliated with Instagram or Meta.
