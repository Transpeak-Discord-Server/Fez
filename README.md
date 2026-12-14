# Fez
Fez, TransBot, and ModMail Discord bots for the Transpeak Discord server.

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
4. Create a `.env` file and add bot tokens
```dotenv
FEZ_TOKEN= # Fez's token
TBOT_TOKEN= # TransBot's token
MODMAIL_TOKEN= # ModMail's token
BOT_CONFIG= # Path to bot config, relative to shared/
DB_HOST= # Hostname of the PostgreSQL server
DB_USERNAME= # PostgreSQL user
DB_PASSWORD= # PostgreSQL user password
DB_DATABASE= # Database to connect to in the PostgreSQL server
```
5. Create the `private` folder and add all private files to it

These are files we could not include in the public repository due to concerns such as copyright

6. Run it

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
7. Hell yeah

## License

Licensed under the GNU Affero General Public License v3. See more in the `LICENSE` file.