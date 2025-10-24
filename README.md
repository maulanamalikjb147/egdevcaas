# How to Run
install requirement
```sh
cd /backed
```
```sh
pip install -r requirements.txt 
```
Running backend outside directory backend
```sh
uvicorn backend.main:app --reload --reload-dir backend
```
Running FE
```sh
cd /frontend
```
```sh
npm run dev
```