ARG PLAYWRIGHT_VERSION=1.60.0
FROM mcr.microsoft.com/playwright/python:v${PLAYWRIGHT_VERSION}-jammy
ARG PLAYWRIGHT_VERSION

WORKDIR /app

# Match the Python package to the browsers bundled in the base image.
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt \
    "playwright==${PLAYWRIGHT_VERSION}" pytest-playwright requests

# Copy the whole repository into the workdir
COPY . /app

# Build the static site once at image build time so the container can boot
# directly into "serve + test" mode without an extra build step.
RUN python3 src/main.py --config e2e/e2e_test_pureblog/config/config.yml

EXPOSE 8000

CMD ["/app/e2e/run.sh"]
