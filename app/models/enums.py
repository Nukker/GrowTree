import enum


class Scope(str, enum.Enum):
    """Visibility of a category/unit: platform-shared vs. user-private."""

    public = "public"
    private = "private"


class Mastery(str, enum.Enum):
    """How well the child grasped the material in a learning record."""

    good = "good"      # 好
    normal = "normal"  # 一般
    review = "review"  # 需复习


class ProgressStatus(str, enum.Enum):
    """A child's completion state for a single unit."""

    not_started = "not_started"
    learning = "learning"
    done = "done"


class ChannelType(str, enum.Enum):
    """A delivery channel for reaching a parent (触达模块)."""

    in_app = "in_app"      # 应用内消息(默认,无需配置)
    email = "email"        # 邮件(用户自填 SMTP)
    wecom = "wecom"        # 企业微信群机器人 webhook


class DeliveryStatus(str, enum.Enum):
    """Outcome of a single delivery attempt on one channel."""

    success = "success"
    failed = "failed"


class ReminderType(str, enum.Enum):
    """A scheduled reminder kind (提醒 / 周报)."""

    daily = "daily"    # 每日未打卡提醒
    weekly = "weekly"  # 每周成长周报


class ContentType(str, enum.Enum):
    """The kind of curated content a public unit carries in the 内容库.

    Drives how the 1:1 `content_detail.body` JSON is shaped and rendered.
    """

    poem = "poem"                  # 古诗
    character = "character"        # 生字
    phonics = "phonics"            # 自然拼读
    word = "word"                  # 英语单词
    number_game = "number_game"    # 数字游戏
    encyclopedia = "encyclopedia"  # 百科知识
