.PHONY: build up logs stop clean shell

build:
	docker-compose build

up:
	docker-compose up --no-deps --build app

jupyter:
	docker-compose up --build jupyter

logs:
	docker-compose logs -f app

stop:
	docker-compose down

clean:
	docker-compose down --rmi all --volumes
