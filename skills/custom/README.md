# 自定义 Skills 目录

这个目录用于存放用户自定义的 Skills。

## 如何创建自定义 Skill

1. 在此目录下创建一个 Python 文件（例如 `my_skill.py`）
2. 继承 `BaseSkill` 类并实现 `execute` 和 `aexecute` 方法
3. 系统会自动加载此目录下的所有 Skill

## 示例

```python
"""自定义 Skill 示例。"""
from skills.base import BaseSkill, SkillMetadata, SkillParameter, SkillResult


class MyCustomSkill(BaseSkill):
    """我的自定义 Skill。"""

    def __init__(self):
        metadata = SkillMetadata(
            name="my_custom_skill",
            description="这是一个自定义 Skill 示例",
            parameters=[
                SkillParameter(
                    name="input",
                    type="string",
                    description="输入参数",
                    required=True,
                ),
            ],
            category="custom",
            tags=["custom", "example"],
            version="1.0.0",
            author="Your Name",
        )
        super().__init__(metadata)

    def execute(self, **kwargs) -> SkillResult:
        """执行 Skill。"""
        try:
            validated = self.validate_params(kwargs)
            input_text = validated["input"]
            
            # 你的业务逻辑
            result = f"处理结果: {input_text}"
            
            return SkillResult(
                success=True,
                data={"result": result},
            )
        except Exception as e:
            return SkillResult(success=False, error=str(e))

    async def aexecute(self, **kwargs) -> SkillResult:
        """异步执行。"""
        return self.execute(**kwargs)
```

## 注意事项

- Skill 类名必须以 `Skill` 结尾
- 每个文件只能定义一个 Skill 类
- Skill 名称（`name`）必须全局唯一
- 文件名建议使用小写加下划线（例如 `my_skill.py`）
