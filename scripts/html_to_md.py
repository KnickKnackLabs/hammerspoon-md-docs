#!/usr/bin/env -S uv run
# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "beautifulsoup4>=4.12",
#     "lxml>=5.0",
# ]
# ///
"""
Convert Hammerspoon HTML docs to clean markdown.

Usage: uv run html_to_md.py < input.html > output.md
"""

import sys
from bs4 import BeautifulSoup, NavigableString


def get_text(element):
    """Get text content, stripping whitespace."""
    if element is None:
        return ""
    return element.get_text(strip=True)


def convert_inline(element):
    """Convert an element to markdown, handling inline formatting."""
    if element is None:
        return ""

    parts = []
    for child in element.children:
        if isinstance(child, NavigableString):
            parts.append(str(child))
        elif child.name == 'code':
            parts.append(f"`{child.get_text()}`")
        elif child.name == 'a':
            href = child.get('href', '')
            text = child.get_text()
            parts.append(f"[{text}]({href})")
        elif child.name in ('p', 'span', 'div'):
            parts.append(convert_inline(child))
        elif child.name == 'ul':
            # Handle nested lists
            items = []
            for li in child.find_all('li', recursive=False):
                items.append(f"  - {convert_inline(li)}")
            parts.append('\n' + '\n'.join(items))
        else:
            parts.append(child.get_text())

    return ''.join(parts).strip()


def convert_list_items(element):
    """Convert a list or list-like element to markdown list items."""
    if element is None:
        return []

    items = []
    for li in element.find_all('li', recursive=False):
        text = convert_inline(li)
        items.append(f"- {text}")

    return items


def extract_api_entry(table):
    """Extract API entry data from a table element."""
    entry = {}

    for row in table.find_all('tr'):
        th = row.find('th')
        td = row.find('td')

        if th and td:
            key = get_text(th).lower()

            if key == 'signature':
                entry['signature'] = get_text(td)
            elif key == 'type':
                entry['type'] = get_text(td)
            elif key == 'description':
                entry['description'] = convert_inline(td)
            elif key == 'parameters':
                entry['parameters'] = convert_list_items(td.find('ul'))
            elif key == 'returns':
                entry['returns'] = convert_list_items(td.find('ul'))
            elif key == 'notes':
                entry['notes'] = convert_list_items(td.find('ul'))
            elif key == 'source':
                link = td.find('a')
                if link:
                    entry['source'] = link.get('href', '')

    return entry


def format_entry(name, entry):
    """Format an API entry as markdown."""
    lines = []

    # Header with name
    lines.append(f"### {name}")
    lines.append("")

    # Signature as code block
    if 'signature' in entry:
        lines.append(f"`{entry['signature']}`")
        lines.append("")

    # Description
    if 'description' in entry:
        lines.append(entry['description'])
        lines.append("")

    # Parameters
    if entry.get('parameters'):
        lines.append("**Parameters:**")
        lines.extend(entry['parameters'])
        lines.append("")

    # Returns
    if entry.get('returns'):
        lines.append("**Returns:**")
        lines.extend(entry['returns'])
        lines.append("")

    # Notes
    if entry.get('notes'):
        lines.append("**Notes:**")
        lines.extend(entry['notes'])
        lines.append("")

    # Source link
    if 'source' in entry:
        lines.append(f"[Source]({entry['source']})")
        lines.append("")

    return '\n'.join(lines)


def html_to_markdown(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    lines = []

    # Extract module name and description from header
    header = soup.find('header')
    if header:
        h1 = header.find('h1')
        if h1:
            # Extract just the module name (e.g., "hs.alert" from "docs » hs.alert")
            full_text = get_text(h1)
            if '»' in full_text:
                module_name = full_text.split('»')[-1].strip()
            else:
                module_name = full_text
            lines.append(f"# {module_name}")
            lines.append("")

        # Description is usually in a <p> after the h1
        desc = header.find('p')
        if desc:
            lines.append(convert_inline(desc))
            lines.append("")

    # Process each documentation section (h4) and its entries
    for h4 in soup.find_all('h4', class_='documentation-section'):
        section_name = get_text(h4)
        lines.append(f"## {section_name}")
        lines.append("")

        # Find all entries between this h4 and the next h4
        # Entries are in <section> elements containing h5 + table
        sibling = h4.find_next_sibling()
        while sibling:
            # Stop if we hit the next section header
            if sibling.name == 'h4':
                break

            # Process section elements containing API entries
            if sibling.name == 'section':
                h5 = sibling.find('h5')
                table = sibling.find('table')
                if h5 and table:
                    name = get_text(h5)
                    entry = extract_api_entry(table)
                    lines.append(format_entry(name, entry))

            sibling = sibling.find_next_sibling()

    return '\n'.join(lines)


def main():
    html = sys.stdin.read()
    markdown = html_to_markdown(html)
    sys.stdout.write(markdown)


if __name__ == "__main__":
    main()
