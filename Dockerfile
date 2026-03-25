FROM python:3.10

ENV PYTHONUNBUFFERED=1

WORKDIR /shopproject

COPY requirements.txt requirements.txt

RUN pip install --upgrade pip
RUN pip install -r requirements.txt

COPY shopproject .
