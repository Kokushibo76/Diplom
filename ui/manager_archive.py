import shutil
import zipfile
from pathlib import Path
from typing import List


class ArchiveManager:


    def __init__(self, resume_dir: Path):
        self.resume_dir = resume_dir

    def archive_and_cleanup(self, new_pdfs: List[Path]) -> None:
        
        archive_path = self.resume_dir / "resumes.zip"
        vacancy_dirs: set[Path] = {
            p.parent for p in new_pdfs if p.parent != self.resume_dir
        }

        with zipfile.ZipFile(archive_path, "a", zipfile.ZIP_DEFLATED) as zf:
            for pdf_path in new_pdfs:
                arcname = pdf_path.name
                if pdf_path.parent != self.resume_dir:
                    arcname = f"{pdf_path.parent.name}/{pdf_path.name}"
                zf.write(pdf_path, arcname)

        for pdf_path in new_pdfs:
            pdf_path.unlink(missing_ok=True)
        for vdir in vacancy_dirs:
            if vdir.exists():
                try:
                    vdir.rmdir()
                except OSError:
                    pass

    def copy_pdf_for_vacancy(self, candidate: dict, source_pdf: Path | None) -> Path | None:
        
        if not source_pdf or not source_pdf.exists():
            return None
        safe_name = self._safe(candidate["ФИО"][:50])
        filename = f"{safe_name}_{candidate['resume_id']}.pdf"
        dest_dir = self.resume_dir / self._safe(candidate["vacancy_name"])
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest_path = dest_dir / filename
        if dest_path.exists():
            return dest_path
        shutil.copy2(source_pdf, dest_path)
        return dest_path

    @staticmethod
    def _safe(name: str) -> str:
        
        for ch in r'<>:"|?*\/':
            name = name.replace(ch, "_")
        return name[:100].strip()
