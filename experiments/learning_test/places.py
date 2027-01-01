"""Place names among the topics (countries, regions, cities, nationalities). 'X + Japan' is a study setting, not an idea."""
import functools, re
from pathlib import Path
EXTRA = """africa america asia europe eurasia oceania antarctica arctic usa us uk england scotland wales britain korea russia taiwan iran vietnam laos syria tanzania bolivia venezuela
moldova macedonia czechoslovakia yugoslavia ussr soviet balkans caribbean mediterranean scandinavia sahara sahel himalaya himalayas himalayan alps andes amazon amazonia tibet tibetan
california texas florida alaska hawaii ontario quebec alberta manitoba saskatchewan queensland victoria tasmania bavaria catalonia andalusia sicily sardinia crete punjab kerala karnataka maharashtra gujarat rajasthan
bihar odisha bengal assam hokkaido okinawa java sumatra borneo kalimantan sulawesi sichuan yunnan guangdong xinjiang shandong beijing shanghai wuhan guangzhou shenzhen delhi mumbai chennai kolkata
chinese japanese indian american african european asian australian brazilian canadian mexican russian turkish iranian korean taiwanese thai indonesian malaysian nigerian ethiopian egyptian saudi israeli italian spanish french german british polish
indo-gangetic gangetic yangtze mekong nile danube rhine ganges anatolia iberian iberia maghreb levant patagonia siberia manchuria scandinavian nordic baltic midwest midwestern aegean adriatic baikal
michigan wisconsin minnesota iowa illinois ohio pennsylvania massachusetts connecticut virginia carolina georgia alabama mississippi louisiana arkansas oklahoma kansas nebraska colorado utah nevada arizona oregon washington idaho montana wyoming
paulo janeiro york angeles francisco""".split()


@functools.lru_cache(1)
def _words():
    one, many = set(EXTRA), set()
    for n in (Path(__file__).parent / "places.txt").read_text().split("\n"):      # countries and time-zone cities, from the public tz database
        if not n:
            continue
        (many if " " in n else one).add(n)
    return frozenset(one - {"center", "east", "west", "north", "south", "central", "general", "knox", "marigot", "guinea", "jersey", "chad", "nelson", "troll", "male", "nome", "vincennes", "reunion", "man",
                            "oral", "wake", "davis", "darwin", "easter", "christmas", "stanley", "anchorage", "phoenix", "palmer", "regina", "canary", "niger", "java"}), frozenset(many)


def is_place(name):
    t = name.lower(); one, many = _words(); return bool(set(re.findall(r"[a-z]+", t)) & one) or any(re.search(rf"\b{re.escape(p)}\b", t) for p in many)
