import re

file_path = r'c:\pavithra\django project\palakkadewastemanagement\palakkade\templates\gis_map_new.html'

with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

def fix_split_tag(match):
    tag = match.group(0)
    fixed_tag = re.sub(r'\s*\n\s*', ' ', tag)
    return fixed_tag

# Regex for {{ ... }} and {% ... %}
pattern = re.compile(r'(\{\{.*?\}\})|(\{\%.*?\%\})', re.DOTALL)

new_content = pattern.sub(fix_split_tag, content)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(new_content)

print("Done fixing tags.")
