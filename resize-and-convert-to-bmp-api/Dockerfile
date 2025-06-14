FROM python:3.12-slim-bookworm

RUN pip install flask pillow requests

WORKDIR /usr/src/app
COPY resize-and-convert-to-bmp-api.py.py .
EXPOSE 8000
CMD [ "python3", "/usr/src/app/resize-and-convert-to-bmp-api.py.py" ]
