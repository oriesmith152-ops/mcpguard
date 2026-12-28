FROM python:3.12-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=8787 \
    MCPGUARD_DATA_DIR=/app/data

COPY scanner.py server.py cli.py license.py mailer.py dodo_webhook.py share_card.py token_check.py ai_check.py health_monitor.py checkout_config.json KNOWN_LIMITATIONS.md ./
COPY static ./static

RUN mkdir -p /app/data

EXPOSE 8787

CMD ["python3", "server.py"]
