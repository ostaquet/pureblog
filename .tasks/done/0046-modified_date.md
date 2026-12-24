# Problem to solve

Site Audit detected meaningful content changes on this page between crawls (headings, link structure, or a significant change in word count), but the page either declares no modification date or its declared modification date didn't change. Without an up-to-date dateModified, search engines and AI tools can't tell how current the page is - your updates exist, but nothing machine-readable announces them.

## How to fix

If the page has no modification date, add dateModified to its schema markup or an article:modified_time meta tag. Use a modified date in the front matter of the markdown to keep track of this.

On the generated page in HTML, we will put the date and if the page has a modified tag in the front matter we add "(last edition YYYY-MM-DD)". The last edition must be translated with appropriated translation in the config.