"""文件入库追踪系统 - 记录已入库文件的元数据"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional


@dataclass
class FileRecord:
    """文件入库记录"""
    file_path: str
    file_name: str
    file_hash: str  # 文件内容的 MD5 哈希
    file_size: int  # 文件大小（字节）
    ingested_at: str  # 入库时间
    chunk_count: int  # 切分的块数
    last_modified: float  # 文件最后修改时间


class FileTracker:
    """文件追踪器 - 管理已入库文件的记录"""

    def __init__(self, tracker_file: Path):
        self.tracker_file = tracker_file
        self.records: Dict[str, FileRecord] = {}
        self._load()

    def _load(self):
        """从文件加载记录"""
        if self.tracker_file.exists():
            try:
                with open(self.tracker_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.records = {
                        path: FileRecord(**record)
                        for path, record in data.items()
                    }
            except Exception as e:
                print(f"[WARN] 加载追踪文件失败: {e}")
                self.records = {}

    def _save(self):
        """保存记录到文件"""
        self.tracker_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.tracker_file, 'w', encoding='utf-8') as f:
            data = {path: asdict(record) for path, record in self.records.items()}
            json.dump(data, f, ensure_ascii=False, indent=2)

    @staticmethod
    def _compute_file_hash(file_path: Path) -> str:
        """计算文件的 MD5 哈希"""
        md5 = hashlib.md5()
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(8192), b''):
                md5.update(chunk)
        return md5.hexdigest()

    def is_file_changed(self, file_path: Path) -> bool:
        """检查文件是否已修改（相比上次入库）"""
        path_str = str(file_path.resolve())

        # 文件不在记录中，视为新文件
        if path_str not in self.records:
            return True

        record = self.records[path_str]

        # 检查文件大小
        current_size = file_path.stat().st_size
        if current_size != record.file_size:
            return True

        # 检查最后修改时间
        current_mtime = file_path.stat().st_mtime
        if abs(current_mtime - record.last_modified) > 1:  # 允许 1 秒误差
            return True

        # 检查文件哈希（最可靠但最慢）
        current_hash = self._compute_file_hash(file_path)
        if current_hash != record.file_hash:
            return True

        return False

    def add_file(self, file_path: Path, chunk_count: int):
        """添加文件到追踪记录"""
        path_str = str(file_path.resolve())
        stat = file_path.stat()

        record = FileRecord(
            file_path=path_str,
            file_name=file_path.name,
            file_hash=self._compute_file_hash(file_path),
            file_size=stat.st_size,
            ingested_at=datetime.now().isoformat(),
            chunk_count=chunk_count,
            last_modified=stat.st_mtime,
        )

        self.records[path_str] = record
        self._save()

    def remove_file(self, file_path: Path):
        """从追踪记录中移除文件"""
        path_str = str(file_path.resolve())
        if path_str in self.records:
            del self.records[path_str]
            self._save()

    def get_new_or_modified_files(self, file_paths: List[Path]) -> List[Path]:
        """获取新增或已修改的文件列表"""
        return [f for f in file_paths if self.is_file_changed(f)]

    def get_all_records(self) -> List[FileRecord]:
        """获取所有记录"""
        return list(self.records.values())

    def clear(self):
        """清空所有记录"""
        self.records = {}
        self._save()
