# syntax=docker/dockerfile:1
# Dua tahap: build (dan vet) server Go dengan dashboard ter-embed,
# lalu kirim hanya binary statis di atas image kosong.

FROM golang:1.27-alpine AS server
WORKDIR /src
ENV CGO_ENABLED=0 GOFLAGS=-buildvcs=false
COPY go.mod go.sum ./
RUN go mod download
COPY . .
RUN go vet ./... && go build -trimpath -ldflags="-s -w" -o /out/deteksi-jatuh .

FROM scratch
COPY --from=server /out/deteksi-jatuh /deteksi-jatuh
USER 1000:1000
ENV APP_PORT=8000 GIN_MODE=release TZ=Asia/Jakarta
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s CMD ["/deteksi-jatuh", "healthcheck"]
ENTRYPOINT ["/deteksi-jatuh"]
