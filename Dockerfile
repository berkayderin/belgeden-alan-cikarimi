# Demo imajı: Gradio arayüzü + Tesseract. Hetzner/Dokploy gibi bir sunucuda 7860 portundan açılır.
#   docker build -t fis-demo .
#   docker run -p 7860:7860 fis-demo
# Eğitilmiş modeller depoda yok; sunucuda /app/models klasörüne bağlanır (Dokploy: Mounts).
# models/ yoksa yalnızca A yöntemi çalışır.
FROM python:3.12-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-eng tesseract-ocr-tur \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements-demo.txt .
RUN pip install --no-cache-dir --extra-index-url https://download.pytorch.org/whl/cpu -r requirements-demo.txt

COPY src/ src/
COPY app/ app/
# Demo örnekleri: yalnızca açık lisanslı SROIE test fişleri (Türkçe fişler sunucuya konmaz)
COPY data/demo/ data/sroie/test/

ENV GRADIO_SERVER_NAME=0.0.0.0 GRADIO_SERVER_PORT=7860
EXPOSE 7860
CMD ["python", "app/app.py"]
