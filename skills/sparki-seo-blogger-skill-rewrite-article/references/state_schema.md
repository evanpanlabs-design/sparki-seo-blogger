# State Schema Reference

## Issue

```python
class Issue(TypedDict):
    location: str
    original: str
    problem: str
    suggestion: str
    revised: str | None
```

## DimensionResult

```python
class DimensionResult(TypedDict):
    dimension: str
    score: float
    issues: list[Issue]
    suggestions: list[str]
```

## QCResult

```python
class QCResult(TypedDict):
    passed: bool
    overall_score: float
    dimensions: list[DimensionResult]
    checked_at: str
```

## ArticleRewriterInput

```python
class ArticleRewriterInput(TypedDict):
    article_markdown: str
    qc_result: dict
    project_name: str
    task_id: str
```

## ArticleRewriterOutput

```python
class ArticleRewriterOutput(TypedDict):
    success: bool
    revised_article: str | None
    revisions_applied: list[str]
    error: str | None
```