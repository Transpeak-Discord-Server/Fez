# Fez
Fez and TransBot Discord bots for the Transpeak Discord server.

## Setup

### Windows

Windows users should use WSL and follow the instructions for Linux.
Running the bots natively is likely to work, but is not supported.

### Linux

1. Install system dependencies

(Debian-based distros)
```shell
sudo apt update
sudo apt install python3-venv
```
2. Clone the repo
```shell
git clone https://github.com/Transpeak-Discord-Server/Fez.git
cd Fez
```
3. Set up venv
```shell
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```
4. Start a postgres server
https://www.postgresql.org/docs/current/server-start.html
5. Create a `.env` file and add bot tokens and database information
```dotenv
FEZ_TOKEN= # Fez's token
TBOT_TOKEN= # TransBot's token
MODMAIL_TOKEN= # ModMail's token
BOT_CONFIG= # Path to bot config, relative to shared/
DB_USERNAME= #username needed for db
DB_PASSWORD= #password for the db
DB_HOST= #hostname for the database
DB_DATABASE= #name of the database
```
6. Create the `private` folder and add all private files to it

See Private Files below for the required files

7. Run it

   (from the project root)
* Fez
```shell
python -m Bots.Fez
```
* TransBot
```shell
python -m Bots.TransBot
```
* ModMail
```
python -m Bots.ModMail
```
7. Hell yeah

## Private Files

```tree
private
└── images
    ├── ash_staff_command.gif
    └── luna_staff_command.png
```
