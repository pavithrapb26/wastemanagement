import re

file_path = r'c:\pavithra\django project\palakkadewastemanagement\palakkade\templates\gis_map_new.html'

with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Pattern to find {{ ... }} that spans multiple lines
# We use re.DOTALL to match across newlines, but we only want to match the ones that actually have newlines
def fix_split_tag(match):
    tag = match.group(0)
    # Remove newlines and extra spaces within the tag
    fixed_tag = re.sub(r'\s*\n\s*', ' ', tag)
    return fixed_tag

# Regex for {{ ... }}
pattern = re.compile(r'\{\{.*?\}\}', re.DOTALL)

new_content = pattern.sub(fix_split_tag, content)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(new_content)

print("Done fixing tags.")
