"""COSMOS Windows desktop batch converter (PySide6)."""
import os, sys, json
from pathlib import Path
from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QListWidget, QFileDialog, QComboBox, QProgressBar, QTextEdit, QMessageBox)
from cosmos.engine import convert_pdf

class BatchWorker(QThread):
    progress = Signal(int, str)
    finished = Signal(list)
    def __init__(self, files, output_dir, mode):
        super().__init__(); self.files=files; self.output_dir=output_dir; self.mode=mode
    def run(self):
        results=[]
        for i, source in enumerate(self.files, 1):
            name=Path(source).stem + ".docx"
            target=Path(self.output_dir) / name
            # Avoid overwriting files when input names are duplicated.
            if target.exists(): target=Path(self.output_dir) / f"{Path(source).stem}_{i}.docx"
            try:
                report=convert_pdf(source, str(target), mode=self.mode)
                report_path=target.with_suffix(".report.json")
                report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
                results.append({"source":source,"output":str(target),"ok":True,"report":report})
                self.progress.emit(i, f"Converted: {Path(source).name}")
            except Exception as exc:
                results.append({"source":source,"ok":False,"error":str(exc)})
                self.progress.emit(i, f"Failed: {Path(source).name} — {exc}")
        self.finished.emit(results)

class CosmosDesktop(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("COSMOS Universal Mathematical PDF to Word Converter"); self.resize(820, 620)
        self.files=[]; self.output_dir=str(Path.home()/"Documents"/"COSMOS Output")
        central=QWidget(); self.setCentralWidget(central); layout=QVBoxLayout(central)
        title=QLabel("COSMOS UNIVERSAL MATHEMATICAL PDF TO WORD CONVERTER"); title.setStyleSheet("font-size:18px;font-weight:700;padding:8px")
        layout.addWidget(title); layout.addWidget(QLabel("Select multiple mathematical PDFs and convert them together."))
        row=QHBoxLayout(); self.add_btn=QPushButton("Add PDF files…"); self.remove_btn=QPushButton("Remove selected"); self.clear_btn=QPushButton("Clear list")
        self.add_btn.clicked.connect(self.add_files); self.remove_btn.clicked.connect(self.remove_selected); self.clear_btn.clicked.connect(self.clear_files)
        row.addWidget(self.add_btn); row.addWidget(self.remove_btn); row.addWidget(self.clear_btn); layout.addLayout(row)
        self.list=QListWidget(); layout.addWidget(self.list)
        settings=QHBoxLayout(); settings.addWidget(QLabel("Conversion mode:")); self.mode=QComboBox(); self.mode.addItem("Exact layout + editable content","balanced"); self.mode.addItem("Mathematical accuracy","math"); self.mode.addItem("Original appearance","appearance"); settings.addWidget(self.mode)
        self.output_label=QLabel("Output: "+self.output_dir); self.output_btn=QPushButton("Choose output folder…"); self.output_btn.clicked.connect(self.choose_output); settings.addWidget(self.output_btn); layout.addLayout(settings)
        self.convert_btn=QPushButton("Convert all selected PDFs to Word"); self.convert_btn.clicked.connect(self.convert_all); layout.addWidget(self.convert_btn)
        self.progress=QProgressBar(); layout.addWidget(self.progress); self.log=QTextEdit(); self.log.setReadOnly(True); layout.addWidget(self.log)
        self.setStyleSheet("QMainWindow{background:#f5f7fb} QPushButton{padding:9px 14px} QListWidget,QTextEdit{background:white;border:1px solid #dce2ed;border-radius:7px}")
    def add_files(self):
        paths,_=QFileDialog.getOpenFileNames(self,"Select PDF files","","PDF files (*.pdf)")
        for path in paths:
            if path not in self.files: self.files.append(path); self.list.addItem(path)
    def remove_selected(self):
        for item in self.list.selectedItems():
            path=item.text(); self.files.remove(path); self.list.takeItem(self.list.row(item))
    def clear_files(self): self.files=[]; self.list.clear()
    def choose_output(self):
        folder=QFileDialog.getExistingDirectory(self,"Choose output folder",self.output_dir)
        if folder: self.output_dir=folder; self.output_label.setText("Output: "+folder)
    def convert_all(self):
        if not self.files: QMessageBox.information(self,"No PDFs selected","Add one or more PDF files first."); return
        os.makedirs(self.output_dir,exist_ok=True); self.progress.setRange(0,len(self.files)); self.progress.setValue(0)
        self.convert_btn.setEnabled(False); self.worker=BatchWorker(self.files,self.output_dir,self.mode.currentData())
        self.worker.progress.connect(self.on_progress); self.worker.finished.connect(self.on_finished); self.worker.start()
    def on_progress(self, count, message): self.progress.setValue(count); self.log.append(message)
    def on_finished(self, results):
        self.convert_btn.setEnabled(True); good=sum(1 for r in results if r["ok"]); bad=len(results)-good
        self.log.append(f"Finished: {good} converted, {bad} failed. Output: {self.output_dir}")
        QMessageBox.information(self,"Batch conversion finished",f"Converted: {good}\nFailed: {bad}\n\nOutput folder:\n{self.output_dir}")

if __name__ == "__main__":
    app=QApplication(sys.argv); window=CosmosDesktop(); window.show(); sys.exit(app.exec())
