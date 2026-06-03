"""Skill 注册表管理。"""
from __future__ import annotations

from typing import Optional

from .base import BaseSkill, SkillRegistry

# 全局 Skill 注册表单例
_global_registry: Optional[SkillRegistry] = None


def get_skill_registry() -> SkillRegistry:
    """获取全局 Skill 注册表。"""
    global _global_registry
    if _global_registry is None:
        _global_registry = SkillRegistry()
        # 自动加载内置 Skills
        _load_builtin_skills()
    return _global_registry


def register_skill(skill: BaseSkill) -> None:
    """注册 Skill 到全局注册表。"""
    registry = get_skill_registry()
    registry.register(skill)


def get_skill(name: str) -> Optional[BaseSkill]:
    """从全局注册表获取 Skill。"""
    registry = get_skill_registry()
    return registry.get(name)


def _load_builtin_skills():
    """加载内置 Skills。"""
    try:
        from .builtin.search import KnowledgeSearchSkill
        from .builtin.summarize import DocumentSummarizeSkill
        from .builtin.analyze import ContentAnalyzeSkill
        from .builtin.mcp_tool import MCPToolCallSkill

        # 注册内置 Skills
        register_skill(KnowledgeSearchSkill())
        register_skill(DocumentSummarizeSkill())
        register_skill(ContentAnalyzeSkill())
        register_skill(MCPToolCallSkill())
    except ImportError as e:
        # 内置 Skills 尚未实现时忽略
        pass

    # 加载自定义 Skills
    _load_custom_skills()


def _load_custom_skills():
    """从 skills/custom 目录加载自定义 Skills。"""
    import importlib.util
    import inspect
    from pathlib import Path

    from config import SETTINGS

    custom_dir = SETTINGS.skills_dir
    if not custom_dir.exists():
        return

    # 遍历所有 .py 文件
    for py_file in custom_dir.glob("*.py"):
        if py_file.name.startswith("_"):
            continue

        try:
            # 动态导入模块
            module_name = f"skills.custom.{py_file.stem}"
            spec = importlib.util.spec_from_file_location(module_name, py_file)
            if spec and spec.loader:
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)

                # 查找 Skill 类（类名以 Skill 结尾）
                for name, obj in inspect.getmembers(module, inspect.isclass):
                    if name.endswith("Skill") and obj.__module__ == module_name:
                        # 实例化并注册
                        skill_instance = obj()
                        register_skill(skill_instance)
                        print(f"[OK] 加载自定义 Skill: {skill_instance.metadata.name}")

        except Exception as e:
            print(f"[ERR] 加载自定义 Skill 失败 {py_file.name}: {e}")
