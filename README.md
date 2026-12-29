# Fez
Fez, TransBot, and ModMail Discord bots for the Transpeak Discord server.

> [!NOTE]
> TransBot is currently not active on Transpeak. Fez is taking on its previous functionality for now.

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
5. Create a `.env` file and add bot tokens, config paths, and database information
```dotenv
FEZ_TOKEN= # Fez's token
TBOT_TOKEN= # TransBot's token
MODMAIL_TOKEN= # ModMail's token
BOT_CONFIG= # Path to bot config, relative to shared/
SERVER_CONFIG= # Path to server-specific bot config, relative to shared/
DB_USERNAME= # Username needed for db
DB_PASSWORD= # Password for the db
DB_HOST= # Hostname for the database
DB_DATABASE= # Name of the database
```
6. Create the `private` folder and add all private files to it

These are files we could not include in the public repository due to concerns such as copyright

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
```shell
python -m Bots.ModMail
```
8. Hell yeah

## License

Licensed under the GNU Affero General Public License v3. See more in the `LICENSE` file.
