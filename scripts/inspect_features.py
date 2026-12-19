"""Print the single-substitution mapping of given GSUB features in a font."""
import sys
from fontTools.ttLib import TTFont

def feature_mapping(font, tag):
    gsub = font["GSUB"].table
    mapping, other = {}, []
    for rec in gsub.FeatureList.FeatureRecord:
        if rec.FeatureTag != tag:
            continue
        for li in rec.Feature.LookupListIndex:
            lk = gsub.LookupList.Lookup[li]
            for st in lk.SubTable:
                st = getattr(st, "ExtSubTable", st)
                if hasattr(st, "mapping"):
                    mapping.update(st.mapping)
                else:
                    other.append((li, lk.LookupType))
    return mapping, other

if __name__ == "__main__":
    font = TTFont(sys.argv[1])
    for tag in sys.argv[2:]:
        m, other = feature_mapping(font, tag)
        print(tag, len(m), "single subs; other lookups:", sorted(set(other)))
        print("  ", dict(list(m.items())[:60]))
