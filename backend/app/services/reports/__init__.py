"""Reports service package (DOCX dossier generation)."""

from app.services.reports.dossier_docx import build_dossier_docx, docx_attachment_response

__all__ = ["build_dossier_docx", "docx_attachment_response"]
