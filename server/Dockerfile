# syntax=docker/dockerfile:1
# Tiga tahap: build dashboard React, build (vet + test) server Go dengan dashboard ter-embed,
# lalu kirim hanya binary statis di atas image kosong.

FROM node:22-alpine AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM golang:1.27-alpine AS server
WORKDIR /src
ENV CGO_ENABLED=0 GOFLAGS=-buildvcs=false
COPY go.mod go.sum ./
RUN go mod download
COPY . .
COPY --from=web /web/dist frontend/dist
RUN go vet ./... && go test ./... && go build -trimpath -ldflags="-s -w" -o /out/deteksi-jatuh .

FROM scratch
COPY --from=server /out/deteksi-jatuh /deteksi-jatuh
USER 1000:1000
ENV APP_PORT=8000 GIN_MODE=release TZ=Asia/Jakarta
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s CMD ["/deteksi-jatuh", "healthcheck"]
ENTRYPOINT ["/deteksi-jatuh"]
