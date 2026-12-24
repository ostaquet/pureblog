# Problem to solve

Parser, search engine and bots are using the logical HTML headers (H1, H2, H3, etc) to structure the text. At the moment, the title of the page is stored as H1 and the name of the blog is stored as H1.

The title of the page must be H1.
The name of the blog should be based for a generic title or header or something but should not be H1.
The subsequent HTML headers in the page should start one level below than the markdown. Typically, the output HTML should have the form:
 - H1 = Title of the page coming from the Markdown header.
 - H2 = The level # of the markdown text.
 - H3 = The level ## of the markdown text.
 - ...

 Update the posts to ensure that we start at # and not ##.
 Adapt the engine to ensure that the HTML output matches my requirements above.
