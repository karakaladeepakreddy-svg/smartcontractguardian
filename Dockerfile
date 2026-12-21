FROM node:20-slim AS web
WORKDIR /web
COPY frontend_poc/client/package.json frontend_poc/client/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend_poc/client/ ./
RUN npm run build

FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt requirements-render.txt ./
RUN pip install --no-cache-dir -r requirements-render.txt -c requirements.txt
# After pip: solc-select (a Slither dependency) installs its own solc wrapper here.
ADD --checksum=sha256:0479d44fdf9c501c25337fdc540419f1593b884a87b47f023da4f1c700fda782 --chmod=755 https://github.com/ethereum/solidity/releases/download/v0.8.20/solc-static-linux /usr/local/bin/solc
COPY . .
COPY --from=web /web/build frontend_poc/client/build
# No AI model or Foundry in this image, so skip generating exploit tests.
ENV PYTHONUNBUFFERED=1 PYTHONUTF8=1 SKIP_POC_GENERATION=1
CMD ["python", "frontend_poc/app.py"]
