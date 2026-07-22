import json
from typing import Literal

from pydantic import BaseModel, Field, field_validator

SEASONS_VALUES: list[Literal["春季", "夏季", "秋季", "冬季", "全年适宜"]] = [
    "春季",
    "夏季",
    "秋季",
    "冬季",
    "全年适宜",
]

KEYWORDS_VALUES: list[str] = [
    "NHK",
    "上野",
    "专业",
    "专业博物馆",
    "世界遗产",
    "东亚艺术",
    "主题乐园",
    "书法",
    "互动体验",
    "代表性建筑",
    "休闲",
    "传统文化",
    "传统艺术",
    "伴手礼",
    "体育博物馆",
    "体育馆",
    "佛寺与神社",
    "公园",
    "六本木",
    "关东",
    "其他",
    "冬季",
    "冲浪",
    "剧场",
    "动漫",
    "博物馆",
    "历史",
    "历史博物馆",
    "历史古迹",
    "历史遗迹",
    "厨具",
    "参观",
    "台场",
    "名牌",
    "咖啡",
    "啤酒",
    "国会",
    "国立美术馆",
    "图书馆",
    "地标",
    "城堡",
    "夏季",
    "夜景",
    "夜景地点",
    "夜生活",
    "媒体",
    "季节性节庆",
    "宫殿",
    "家庭",
    "寺庙",
    "展望",
    "展览",
    "岛屿",
    "峡谷",
    "工艺中心",
    "市场",
    "广播",
    "庭园",
    "建筑",
    "当地市场",
    "当地手工艺",
    "当地祭典",
    "德川幕府",
    "恐龙",
    "摄影",
    "政治",
    "文化",
    "文化遗产",
    "文物",
    "日式庭园",
    "日本美术",
    "时尚",
    "春季",
    "昭和时代",
    "景点",
    "机场",
    "樱花",
    "江户时代",
    "池袋",
    "河畔",
    "活动",
    "浮世绘",
    "海洋馆",
    "海滨",
    "深潜与浮潜",
    "游乐园",
    "游船",
    "湖泊",
    "潜水",
    "潮流",
    "火山",
    "火车站",
    "现代建筑",
    "现代艺术",
    "电子产品",
    "电影节",
    "百货",
    "皇室",
    "皇居",
    "相扑",
    "神社",
    "祭典与节庆",
    "秋季",
    "科学",
    "科学博物馆",
    "竞技场",
    "红叶",
    "约会",
    "纪念馆",
    "纸",
    "美丽风景",
    "美术馆",
    "美食",
    "自然",
    "自然博物馆",
    "自然美景",
    "艺术",
    "艺术与设计",
    "艺术品",
    "艺术节",
    "芝",
    "花园",
    "花火大会",
    "表演艺术",
    "西式庭园",
    "西洋美术",
    "观景台",
    "购物",
    "购物中心",
    "购物街",
    "购物街区",
    "贸易展",
    "赏樱",
    "赏花",
    "运动",
    "运动竞赛",
    "远足",
    "遗迹",
    "邻里地区",
    "酿造厂",
    "长剑",
    "长剑博物馆",
    "陶瓷",
    "音乐",
    "风景区",
    "马拉松",
    "高山",
    "鱼市场",
]


class MetadataFilter(BaseModel):
    model_config = {"extra": "forbid"}

    name: str | None = Field(default=None, description="景点名称，精确匹配")
    address: str | None = Field(default=None, description="地址关键词，精确匹配")
    keywords: list[str] | None = Field(
        default=None,
        description="景点关键词列表",
        json_schema_extra={"items": {"enum": KEYWORDS_VALUES}},  # type: ignore[dict-item]
    )
    seasons: Literal["春季", "夏季", "秋季", "冬季", "全年适宜"] | None = Field(
        default=None, description="适宜季节，从可选值中选取"
    )
    nearby: list[str] | None = Field(default=None, description="附近景点列表")

    @field_validator("seasons")
    @classmethod
    def _validate_seasons(cls, v: str | None) -> str | None:
        if v is not None and v not in SEASONS_VALUES:
            msg = f"seasons must be one of {SEASONS_VALUES}, got '{v}'"
            raise ValueError(msg)
        return v

    @field_validator("keywords")
    @classmethod
    def _validate_keywords(cls, v: list[str] | None) -> list[str] | None:
        if v is not None:
            import logging

            logger = logging.getLogger(__name__)
            expanded: list[str] = []
            for k in v:
                if k in KEYWORDS_VALUES:
                    expanded.append(k)
                else:
                    matches = [std for std in KEYWORDS_VALUES if k in std]
                    if matches:
                        expanded.extend(matches)
                        logger.info(f"Expanded keyword '{k}' -> {matches}")
                    else:
                        expanded.append(k)
                        logger.warning(
                            f"Keyword '{k}' not found in canonical list "
                            f"and no substring match, keeping as-is"
                        )
            return expanded
        return v

    def is_empty(self) -> bool:
        return all(
            v is None for v in [self.name, self.address, self.keywords, self.seasons, self.nearby]
        )

    def to_chroma_filter(self) -> dict:
        conditions: list[dict] = []
        if self.name:
            conditions.append({"name": self.name})
        if self.address:
            conditions.append({"address": self.address})
        if self.keywords:
            if len(self.keywords) == 1:
                conditions.append({"keywords": {"$contains": self.keywords[0]}})
            else:
                conditions.append({"$or": [{"keywords": {"$contains": k}} for k in self.keywords]})
        if self.seasons:
            conditions.append({"seasons": self.seasons})
        if self.nearby:
            if len(self.nearby) == 1:
                conditions.append({"nearby": {"$contains": self.nearby[0]}})
            else:
                conditions.append({"$or": [{"nearby": {"$contains": n}} for n in self.nearby]})
        if len(conditions) == 1:
            return conditions[0]
        if len(conditions) > 1:
            return {"$and": conditions}
        return {}

    def to_display(self) -> dict[str, list[str]]:
        display: dict[str, list[str]] = {}
        if self.name:
            display["景点名称"] = [self.name]
        if self.address:
            display["地址"] = [self.address]
        if self.keywords:
            display["关键词"] = self.keywords
        if self.seasons:
            display["适宜季节"] = [self.seasons]
        if self.nearby:
            display["附近景点"] = self.nearby
        return display

    @classmethod
    def json_schema_str(cls) -> str:
        schema = cls.model_json_schema()
        schema.pop("title", None)
        return json.dumps(schema, ensure_ascii=False, indent=2)
