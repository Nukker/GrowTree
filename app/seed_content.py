# Curated content-library seed data (内容库).
#
# Structure: category name -> {"subject", "content_type", "items": [...]}.
# Each item is {"name": <unit name>, "body": <dict>}; `name` is the unit label
# shown in lists (poem title / character), `body` is the rich detail whose shape
# matches the content_type (see docs/superpowers/specs 内容库 §3.2).
#
# Seeding is idempotent (keyed by unit name within the public category), so this
# file is the single place to grow the library — add items and restart. First
# release curates only 古诗 + 生字; the other four types are wired end-to-end and
# fill in later by appending here, zero code change.
#
# 归属映射: 古诗/生字→语文, 自然拼读/英语单词→英语, 数字游戏→数学, 百科知识→科学.

from app.models.enums import ContentType

# --- 古诗(通用精选,一年级常见启蒙篇目)---
_POEMS = [
    {
        "name": "静夜思",
        "body": {
            "title": "静夜思", "dynasty": "唐", "author": "李白",
            "content": "床前明月光,疑是地上霜。举头望明月,低头思故乡。",
            "note": "描写游子在夜里望月思念故乡的心情。",
        },
    },
    {
        "name": "咏鹅",
        "body": {
            "title": "咏鹅", "dynasty": "唐", "author": "骆宾王",
            "content": "鹅,鹅,鹅,曲项向天歌。白毛浮绿水,红掌拨清波。",
            "note": "相传是骆宾王七岁时所作,描写大白鹅在水中游动的样子。",
        },
    },
    {
        "name": "春晓",
        "body": {
            "title": "春晓", "dynasty": "唐", "author": "孟浩然",
            "content": "春眠不觉晓,处处闻啼鸟。夜来风雨声,花落知多少。",
            "note": "写春天清晨睡醒时的感受,惜春之情溢于言表。",
        },
    },
    {
        "name": "登鹳雀楼",
        "body": {
            "title": "登鹳雀楼", "dynasty": "唐", "author": "王之涣",
            "content": "白日依山尽,黄河入海流。欲穷千里目,更上一层楼。",
            "note": "登高望远,道出站得高才能看得远的道理。",
        },
    },
    {
        "name": "悯农（其二）",
        "body": {
            "title": "悯农（其二）", "dynasty": "唐", "author": "李绅",
            "content": "锄禾日当午,汗滴禾下土。谁知盘中餐,粒粒皆辛苦。",
            "note": "写农民劳作的辛苦,提醒人们珍惜粮食。",
        },
    },
    {
        "name": "古朗月行（节选）",
        "body": {
            "title": "古朗月行（节选）", "dynasty": "唐", "author": "李白",
            "content": "小时不识月,呼作白玉盘。又疑瑶台镜,飞在青云端。",
            "note": "以孩子的眼光写月亮,想象天真有趣。",
        },
    },
    {
        "name": "赋得古原草送别（节选）",
        "body": {
            "title": "赋得古原草送别（节选）", "dynasty": "唐", "author": "白居易",
            "content": "离离原上草,一岁一枯荣。野火烧不尽,春风吹又生。",
            "note": "写野草顽强的生命力,常用来比喻坚韧不屈。",
        },
    },
    {
        "name": "村居",
        "body": {
            "title": "村居", "dynasty": "清", "author": "高鼎",
            "content": "草长莺飞二月天,拂堤杨柳醉春烟。儿童散学归来早,忙趁东风放纸鸢。",
            "note": "描写乡村春景和孩子们放风筝的欢乐。",
        },
    },
    {
        "name": "咏柳",
        "body": {
            "title": "咏柳", "dynasty": "唐", "author": "贺知章",
            "content": "碧玉妆成一树高,万条垂下绿丝绦。不知细叶谁裁出,二月春风似剪刀。",
            "note": "把春风比作剪刀,赞美柳树的美丽。",
        },
    },
    {
        "name": "回乡偶书",
        "body": {
            "title": "回乡偶书", "dynasty": "唐", "author": "贺知章",
            "content": "少小离家老大回,乡音无改鬓毛衰。儿童相见不相识,笑问客从何处来。",
            "note": "写久别回乡的感慨,亲切而略带伤感。",
        },
    },
    {
        "name": "赠汪伦",
        "body": {
            "title": "赠汪伦", "dynasty": "唐", "author": "李白",
            "content": "李白乘舟将欲行,忽闻岸上踏歌声。桃花潭水深千尺,不及汪伦送我情。",
            "note": "用潭水之深比朋友情谊之厚。",
        },
    },
    {
        "name": "早发白帝城",
        "body": {
            "title": "早发白帝城", "dynasty": "唐", "author": "李白",
            "content": "朝辞白帝彩云间,千里江陵一日还。两岸猿声啼不住,轻舟已过万重山。",
            "note": "写乘船顺流而下的轻快心情。",
        },
    },
    {
        "name": "望庐山瀑布",
        "body": {
            "title": "望庐山瀑布", "dynasty": "唐", "author": "李白",
            "content": "日照香炉生紫烟,遥看瀑布挂前川。飞流直下三千尺,疑是银河落九天。",
            "note": "以夸张的想象写庐山瀑布的壮观。",
        },
    },
    {
        "name": "绝句（两个黄鹂）",
        "body": {
            "title": "绝句", "dynasty": "唐", "author": "杜甫",
            "content": "两个黄鹂鸣翠柳,一行白鹭上青天。窗含西岭千秋雪,门泊东吴万里船。",
            "note": "四句四景,色彩明丽,如一幅画。",
        },
    },
    {
        "name": "江雪",
        "body": {
            "title": "江雪", "dynasty": "唐", "author": "柳宗元",
            "content": "千山鸟飞绝,万径人踪灭。孤舟蓑笠翁,独钓寒江雪。",
            "note": "写大雪中独钓的渔翁,意境清冷孤高。",
        },
    },
    {
        "name": "寻隐者不遇",
        "body": {
            "title": "寻隐者不遇", "dynasty": "唐", "author": "贾岛",
            "content": "松下问童子,言师采药去。只在此山中,云深不知处。",
            "note": "一问一答,写出隐者的高远行踪。",
        },
    },
    {
        "name": "画",
        "body": {
            "title": "画", "dynasty": "唐", "author": "王维",
            "content": "远看山有色,近听水无声。春去花还在,人来鸟不惊。",
            "note": "谜语式的小诗,谜底就是一幅画。",
        },
    },
    {
        "name": "风",
        "body": {
            "title": "风", "dynasty": "唐", "author": "李峤",
            "content": "解落三秋叶,能开二月花。过江千尺浪,入竹万竿斜。",
            "note": "不见风字却句句写风,巧妙生动。",
        },
    },
    {
        "name": "小池",
        "body": {
            "title": "小池", "dynasty": "宋", "author": "杨万里",
            "content": "泉眼无声惜细流,树阴照水爱晴柔。小荷才露尖尖角,早有蜻蜓立上头。",
            "note": "描写初夏小池的生机,清新可爱。",
        },
    },
    {
        "name": "悯农（其一）",
        "body": {
            "title": "悯农（其一）", "dynasty": "唐", "author": "李绅",
            "content": "春种一粒粟,秋收万颗子。四海无闲田,农夫犹饿死。",
            "note": "对比丰收与饥饿,寄托对农民的同情。",
        },
    },
]

# --- 生字(通用精选,一年级常用字)---
def _char(char, pinyin, strokes, radical, words, sentence):
    return {
        "name": char,
        "body": {
            "char": char, "pinyin": pinyin, "strokes": strokes,
            "radical": radical, "words": words, "sentence": sentence,
        },
    }


_CHARACTERS = [
    _char("日", "rì", 4, "日", ["日子", "生日", "日出"], "早上太阳从东边升起。"),
    _char("月", "yuè", 4, "月", ["月亮", "月饼", "月光"], "十五的月亮又圆又亮。"),
    _char("水", "shuǐ", 4, "水", ["water 水", "水果", "喝水"], "口渴了要多喝水。"),
    _char("火", "huǒ", 4, "火", ["火车", "火苗", "点火"], "火车跑得很快。"),
    _char("山", "shān", 3, "山", ["高山", "山顶", "爬山"], "周末我们一起去爬山。"),
    _char("石", "shí", 5, "石", ["石头", "石桥", "宝石"], "小河里有很多石头。"),
    _char("田", "tián", 5, "田", ["田地", "稻田", "田野"], "农民在田里种水稻。"),
    _char("土", "tǔ", 3, "土", ["泥土", "土地", "尘土"], "种子埋进泥土里。"),
    _char("人", "rén", 2, "人", ["大人", "人们", "好人"], "马路上有很多人。"),
    _char("口", "kǒu", 3, "口", ["嘴口", "门口", "开口"], "请在门口排队。"),
    _char("手", "shǒu", 4, "手", ["小手", "手心", "拍手"], "饭前要洗手。"),
    _char("目", "mù", 5, "目", ["目光", "耳目", "醒目"], "他目不转睛地看书。"),
    _char("大", "dà", 3, "大", ["大小", "大家", "长大"], "大象的鼻子很长。"),
    _char("小", "xiǎo", 3, "小", ["小鸟", "小心", "大小"], "小鸟在枝头唱歌。"),
    _char("上", "shàng", 3, "一", ["上面", "上学", "早上"], "我每天早上去上学。"),
    _char("下", "xià", 3, "一", ["下面", "下雨", "楼下"], "下雨了记得带伞。"),
    _char("中", "zhōng", 4, "丨", ["中间", "中午", "中心"], "他站在队伍中间。"),
    _char("天", "tiān", 4, "大", ["天空", "今天", "白天"], "今天天空很蓝。"),
    _char("木", "mù", 4, "木", ["树木", "木头", "木马"], "公园里有很多树木。"),
    _char("禾", "hé", 5, "禾", ["禾苗", "禾田"], "田里的禾苗绿油油的。"),
    _char("子", "zǐ", 3, "子", ["孩子", "种子", "桌子"], "孩子们在操场上玩。"),
    _char("女", "nǚ", 3, "女", ["女儿", "女孩", "妇女"], "她是个可爱的女孩。"),
    _char("马", "mǎ", 3, "马", ["马儿", "小马", "马路"], "过马路要看红绿灯。"),
    _char("鸟", "niǎo", 5, "鸟", ["小鸟", "鸟窝", "飞鸟"], "小鸟在天上飞。"),
    _char("鱼", "yú", 8, "鱼", ["金鱼", "小鱼", "钓鱼"], "鱼儿在水里游来游去。"),
    _char("虫", "chóng", 6, "虫", ["昆虫", "毛虫", "虫子"], "叶子上有一只小虫。"),
    _char("云", "yún", 4, "二", ["白云", "云朵", "乌云"], "天上飘着白云。"),
    _char("雨", "yǔ", 8, "雨", ["下雨", "雨点", "大雨"], "雨点落在窗户上。"),
    _char("风", "fēng", 4, "风", ["大风", "风筝", "春风"], "春风轻轻地吹。"),
    _char("花", "huā", 7, "艹", ["花朵", "开花", "花香"], "花园里开满了花。"),
    _char("草", "cǎo", 9, "艹", ["小草", "草地", "青草"], "草地上有很多小草。"),
    _char("树", "shù", 9, "木", ["大树", "树叶", "种树"], "院子里有一棵大树。"),
]

# --- 自然拼读(26 字母基础发音)---
def _phonics(letter, sound, examples, tip):
    return {"name": letter, "body": {"letter": letter, "sound": sound, "examples": examples, "tip": tip}}


_PHONICS = [
    _phonics("a", "/æ/", ["apple", "ant", "cat"], "短元音 a,嘴巴张大发“ae”。"),
    _phonics("b", "/b/", ["ball", "bird", "bag"], "双唇紧闭再打开,发“布”。"),
    _phonics("c", "/k/", ["cat", "cup", "car"], "多数时候发“克”的音。"),
    _phonics("d", "/d/", ["dog", "door", "duck"], "舌尖抵上齿龈,发“得”。"),
    _phonics("e", "/e/", ["egg", "elephant", "bed"], "短元音 e,嘴巴微张发“ê”。"),
    _phonics("f", "/f/", ["fish", "fan", "frog"], "上齿咬下唇,送气发“付”。"),
    _phonics("g", "/g/", ["girl", "goat", "gate"], "喉咙用力,发“哥”。"),
    _phonics("h", "/h/", ["hat", "hen", "house"], "轻轻呼气,发“喝”。"),
    _phonics("i", "/ɪ/", ["ink", "igloo", "pig"], "短元音 i,发“衣”的短音。"),
    _phonics("j", "/dʒ/", ["jam", "jump", "juice"], "发“之”加“衣”的音。"),
    _phonics("k", "/k/", ["kite", "key", "king"], "和 c 一样发“克”。"),
    _phonics("l", "/l/", ["lion", "leg", "leaf"], "舌尖抵上齿龈,发“了”。"),
    _phonics("m", "/m/", ["moon", "map", "milk"], "闭上嘴巴哼,发“摸”。"),
    _phonics("n", "/n/", ["nose", "net", "nut"], "舌尖抵上齿龈鼻音,发“呢”。"),
    _phonics("o", "/ɒ/", ["orange", "ox", "dog"], "短元音 o,嘴巴圆张发“哦”。"),
    _phonics("p", "/p/", ["pig", "pen", "pan"], "双唇紧闭送气,发“泼”。"),
    _phonics("q", "/kw/", ["queen", "quick", "quiet"], "q 后常跟 u,发“克乌”。"),
    _phonics("r", "/r/", ["rabbit", "red", "rain"], "舌头卷起,发“若”。"),
    _phonics("s", "/s/", ["sun", "snake", "sock"], "牙齿轻合送气,发“丝”。"),
    _phonics("t", "/t/", ["tiger", "top", "table"], "舌尖抵上齿龈送气,发“特”。"),
    _phonics("u", "/ʌ/", ["umbrella", "up", "cup"], "短元音 u,发“阿”的短音。"),
    _phonics("v", "/v/", ["van", "vase", "violin"], "上齿咬下唇振动,发“乌”。"),
    _phonics("w", "/w/", ["water", "window", "wolf"], "双唇拢圆,发“乌”。"),
    _phonics("x", "/ks/", ["box", "fox", "six"], "常在词尾,发“克斯”。"),
    _phonics("y", "/j/", ["yes", "yellow", "yo-yo"], "词首发“也”的音。"),
    _phonics("z", "/z/", ["zoo", "zebra", "zip"], "牙齿轻合振动,发“兹”。"),
]

# --- 英语单词(常见启蒙词,按主题)---
def _word(word, phonetic, meaning, category, example):
    return {"name": word, "body": {"word": word, "phonetic": phonetic, "meaning": meaning, "category": category, "example": example}}


_WORDS = [
    _word("apple", "/ˈæp.əl/", "苹果", "水果", "I eat an apple every day."),
    _word("banana", "/bəˈnɑː.nə/", "香蕉", "水果", "The monkey likes banana."),
    _word("orange", "/ˈɒr.ɪndʒ/", "橙子", "水果", "This orange is sweet."),
    _word("cat", "/kæt/", "猫", "动物", "The cat is sleeping."),
    _word("dog", "/dɒɡ/", "狗", "动物", "My dog can run fast."),
    _word("bird", "/bɜːd/", "鸟", "动物", "A bird is flying."),
    _word("fish", "/fɪʃ/", "鱼", "动物", "Fish live in water."),
    _word("red", "/red/", "红色", "颜色", "The apple is red."),
    _word("blue", "/bluː/", "蓝色", "颜色", "The sky is blue."),
    _word("green", "/ɡriːn/", "绿色", "颜色", "The grass is green."),
    _word("yellow", "/ˈjel.əʊ/", "黄色", "颜色", "The sun is yellow."),
    _word("one", "/wʌn/", "一", "数字", "I have one nose."),
    _word("two", "/tuː/", "二", "数字", "I have two eyes."),
    _word("three", "/θriː/", "三", "数字", "There are three cats."),
    _word("mother", "/ˈmʌð.ər/", "妈妈", "家庭", "I love my mother."),
    _word("father", "/ˈfɑː.ðər/", "爸爸", "家庭", "My father is tall."),
    _word("hand", "/hænd/", "手", "身体", "Wash your hands."),
    _word("eye", "/aɪ/", "眼睛", "身体", "Close your eyes."),
    _word("water", "/ˈwɔː.tər/", "水", "食物", "I drink water."),
    _word("milk", "/mɪlk/", "牛奶", "食物", "The baby drinks milk."),
]

# --- 数字游戏(亲子数学小活动)---
def _game(name, goal, material, steps):
    return {"name": name, "body": {"title": name, "goal": goal, "material": material, "steps": steps}}


_NUMBER_GAMES = [
    _game("数一数", "认识 1-5", "5 颗糖果或积木",
          ["把糖果排成一行", "指着糖果和孩子一起数：1、2、3、4、5", "问孩子一共有几颗"]),
    _game("比多少", "比较数量多少", "两堆纽扣",
          ["分成一堆 3 个、一堆 5 个", "让孩子看哪堆多", "一一对应数一数验证"]),
    _game("凑十游戏", "理解 10 的组成", "10 根手指",
          ["伸出 10 根手指", "藏起几根,问还剩几根", "说出几加几等于 10"]),
    _game("认识形状", "认识圆形方形三角形", "积木或卡片",
          ["拿出不同形状的积木", "说出每个形状的名字", "在家里找找相同形状的东西"]),
    _game("排排队", "认识顺序 1-10", "10 张数字卡片",
          ["打乱数字卡片", "让孩子按 1 到 10 排好", "倒过来从 10 排到 1"]),
    _game("加法小超市", "学习 5 以内加法", "小玩具当商品",
          ["给每个玩具标 1-3 元的价格", "买两样东西", "算一算一共花多少钱"]),
    _game("分水果", "理解平均分（除法启蒙）", "6 个水果、2 个盘子",
          ["把 6 个水果分到 2 个盘子", "让每盘一样多", "数一数每盘几个"]),
    _game("钟表认整点", "认识整点时间", "玩具钟或画的钟面",
          ["把分针指向 12", "转动时针到某个数字", "读出现在是几点"]),
    _game("找规律", "发现简单规律", "红蓝两色积木",
          ["摆出红蓝红蓝的规律", "让孩子接着往下摆", "换成两红一蓝再试"]),
    _game("数字连线", "熟悉 1-10 顺序", "画有数字点的纸",
          ["纸上散布标了 1-10 的点", "按数字顺序连线", "看看连出了什么图案"]),
]

# --- 百科知识(十万个为什么,幼儿版)---
def _enc(question, answer, tags):
    return {"name": question, "body": {"title": question, "answer": answer, "tags": tags}}


_ENCYCLOPEDIA = [
    _enc("为什么天是蓝色的？",
         "太阳光里有很多种颜色,当阳光穿过空气时,蓝色的光最容易被空气散开,散向四面八方,所以我们抬头看到的天空是蓝色的。",
         ["自然", "光"]),
    _enc("鱼为什么能在水里呼吸？",
         "鱼的身体两侧有鳃。水从嘴里进去,流过鳃时,鳃能把水里的氧气留下来送进身体,鱼就能呼吸了。",
         ["动物", "身体"]),
    _enc("为什么会有白天和黑夜？",
         "地球一边自己转圈圈。转到面对太阳的一面就是白天,转到背对太阳的一面就是黑夜,转一圈刚好一天。",
         ["地球", "天文"]),
    _enc("彩虹是怎么来的？",
         "下过雨后空气里有很多小水珠。阳光照进小水珠会被分成红橙黄绿蓝靛紫七种颜色,弯弯地挂在天上就是彩虹。",
         ["自然", "光"]),
    _enc("为什么小鸟会飞？",
         "小鸟的骨头很轻,还长着羽毛和翅膀。扇动翅膀能把空气往下压,身体就被托起来飞上天了。",
         ["动物"]),
    _enc("植物为什么是绿色的？",
         "植物的叶子里有叫叶绿素的东西,它是绿色的,还能帮植物利用阳光做出食物,所以叶子看起来绿绿的。",
         ["植物"]),
    _enc("为什么冬天会下雪？",
         "冬天很冷,天上的小水珠冻成了小冰晶。冰晶越结越大变成雪花,飘落下来就是下雪了。",
         ["自然", "天气"]),
    _enc("蜜蜂为什么要采蜜？",
         "蜜蜂把花里的花蜜带回家做成蜂蜜,当作食物过冬。它采蜜时还帮花朵传播花粉,让花结出果实。",
         ["动物", "植物"]),
    _enc("为什么打雷会闪电？",
         "云里的电碰到一起会发出很亮的光,就是闪电;同时空气被烧得很热猛烈震动,发出很大的声音,就是打雷。",
         ["自然", "天气"]),
    _enc("月亮为什么会变化？",
         "月亮自己不发光,靠反射太阳光。它绕着地球转,我们看到被照亮的部分时多时少,月亮就有了圆缺变化。",
         ["天文"]),
    _enc("为什么种子能长成大树？",
         "种子里藏着小小的芽和养分。有了水、空气和阳光,芽就会钻出泥土,慢慢长高长大,变成大树。",
         ["植物"]),
    _enc("人为什么要睡觉？",
         "白天玩耍学习身体会累。睡觉时身体和大脑好好休息、长身体,睡醒后就又有力气啦。",
         ["身体", "健康"]),
]

# category name -> content grouping
CONTENT_SEED = {
    "古诗": {
        "subject": "语文",
        "content_type": ContentType.poem,
        "items": _POEMS,
    },
    "生字": {
        "subject": "语文",
        "content_type": ContentType.character,
        "items": _CHARACTERS,
    },
    "自然拼读": {
        "subject": "英语",
        "content_type": ContentType.phonics,
        "items": _PHONICS,
    },
    "英语单词": {
        "subject": "英语",
        "content_type": ContentType.word,
        "items": _WORDS,
    },
    "数字游戏": {
        "subject": "数学",
        "content_type": ContentType.number_game,
        "items": _NUMBER_GAMES,
    },
    "百科知识": {
        "subject": "科学",
        "content_type": ContentType.encyclopedia,
        "items": _ENCYCLOPEDIA,
    },
}
