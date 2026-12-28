FROM python:3.12-slim
WORKDIR /app
COPY scanner.py server.py cli.py license.py checkout_config.json ./
RUN mkdir -p /app/data
EXPOSE 8787
ENV HOST=0.0.0.0 PORT=8787
CMD ["python3", "server.py"]
