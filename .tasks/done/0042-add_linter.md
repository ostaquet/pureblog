# Problem to solve

When the user designs his pages, he may forget some basic rules for the writing. We will add a linter in the build process. During the build process, the app will display warning if some rules are not respected for a proper indexing in the search engines and AI chatbots.

The rules are below:
 - The hierarchy of the headers in a markdown file must be respected.
 - The excerpt lenght must be between 110 and 160 characters.
 - The title of an articles must be between 50 and 70 characters.
 - A page must contains at least 50 words.

The system is not blocking. It generates only warning. When a warning is generated, add a short warning and explain how to fix it in the message.

Add the linter during the build process to generate the warning on the console and add the information in the Online visibility article.
