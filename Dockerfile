# Read-only dashboard for Cloud Run: saved results only, no runs, no saved settings (DPV_VIEWER=1).
# Which outputs are shipped is set in .gcloudignore. Cached PDFs, and the paper text kept in extraction records, are
# never included: outputs are cleaned in a separate stage, so the removed text is in no layer of the final image.
FROM python:3.12-slim AS outputs
WORKDIR /clean
COPY outputs outputs
COPY scripts/strip_paper_text.py .
RUN find outputs -iname "*.pdf" -delete && rm -rf outputs/cache outputs/dashboard/private \
    && python strip_paper_text.py outputs

FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 DPV_VIEWER=1 TMPDIR=/tmp TEMP=/tmp TMP=/tmp
WORKDIR /app
COPY requirements.txt .
COPY dpv_dashboard/requirements.txt dpv_dashboard/requirements.txt
RUN pip install --no-cache-dir -r dpv_dashboard/requirements.txt "uvicorn[standard]==0.55.0"
COPY src src
COPY scripts scripts
COPY docs docs
COPY dpv_dashboard dpv_dashboard
COPY --from=outputs /clean/outputs outputs
RUN mkdir -p dashboard-documentation && cp -a outputs/development/codebase-docs/webvowl/. dashboard-documentation/
# DPV_ACCESS_CONFIG points to a private runtime-mounted JSON file; never bake credentials into the image.
# DPV_VIEWER remains independent: team login does not enable execution in this read-only deployment.
CMD exec uvicorn dpv_dashboard.app:app --host 0.0.0.0 --port ${PORT:-8080}
