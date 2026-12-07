FROM ollama/ollama:0.40.18@sha256:1cabd20e1762a7a8444bf4a7110b346d923cd77ab6c97c984434140638c913ec AS upstream
# Copy only the CPU payload into a new image. GPU libraries never enter its layers.
RUN mkdir /cpu && cp -a /usr/lib/ollama/lib*.so* /usr/lib/ollama/llama-* \
    /usr/lib/ollama/*LICENSE* /usr/lib/ollama/*NOTICE* /cpu/ \
    && rm /cpu/libgomp.so*

FROM ubuntu:24.04@sha256:562111b88caa79c71391c0c4d3c2114a7d5c35915c20561fd893cb1e07929e6b AS patched
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates g++ git \
    && rm -rf /var/lib/apt/lists/*
ADD --checksum=sha256:9849f4e04ee35303714e34fbc3ac8ab44ea3e448a95aa182f91e3b9b79c710ec \
    https://go.dev/dl/go1.26.11.linux-amd64.tar.gz /tmp/go.tar.gz
RUN test "$(uname -m)" = x86_64 && tar -C /usr/local -xzf /tmp/go.tar.gz && rm /tmp/go.tar.gz
ENV PATH=/usr/local/go/bin:$PATH GOTOOLCHAIN=local GOMAXPROCS=2 CGO_ENABLED=1
ADD --checksum=sha256:205298799e63978c78b18d9bef2f3e0625e02972364956ce5aefc3c95b36bf29 \
    https://codeload.github.com/ollama/ollama/tar.gz/refs/tags/v0.40.18 /tmp/source.tar.gz
WORKDIR /src
RUN tar -xzf /tmp/source.tar.gz --strip-components=1 && rm /tmp/source.tar.gz
# Backport the released x/net fix for CVE-2026-78661 without changing the CPU ABI.
RUN go get golang.org/x/net@v0.62.0 golang.org/x/crypto@v0.59.0 \
    && go build -p 2 -trimpath -buildmode=pie \
       -ldflags="-s -w -X github.com/ollama/ollama/version.Version=0.40.18-smartprep1" \
       -o /bin/ollama .

FROM ubuntu:24.04@sha256:562111b88caa79c71391c0c4d3c2114a7d5c35915c20561fd893cb1e07929e6b
RUN apt-get update && apt-get upgrade -y \
    && apt-get install -y --no-install-recommends ca-certificates libstdc++6 libgomp1 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=patched /bin/ollama /bin/ollama
COPY --from=patched /src/LICENSE /usr/share/doc/ollama/LICENSE
COPY --from=patched /src/go.mod /src/go.sum /usr/share/doc/ollama/
COPY --from=patched /root/go/pkg/mod/golang.org/x/net@v0.62.0/LICENSE /usr/share/doc/ollama/X_NET_LICENSE
COPY --from=upstream /cpu/ /usr/lib/ollama/
COPY PATCH-NOTICE /usr/share/doc/ollama/PATCH-NOTICE
ENV OLLAMA_HOST=0.0.0.0:11434 OLLAMA_NO_CLOUD=1
EXPOSE 11434
ENTRYPOINT ["/bin/ollama"]
CMD ["serve"]
