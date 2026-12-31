# Privacy

Recipe Box has no accounts, no ads and no tracking. Your recipes are files on your own computer. The people who make Recipe Box do not receive them.

It connects to the internet only for these things:

| When | Where | What is sent | Turn it off |
|---|---|---|---|
| Recipe Box opens, or you check for a newer version | GitHub | A request for the newest version. GitHub sees your internet address, as any website does. | Work offline. Choosing "Stay on this version" stops asking, not looking. |
| A recipe has a food the app does not know | The United States food database (FoodData Central) | The name of the food | Settings, Adding recipes, Look up foods it does not know |
| You look at the nutrition of a recipe | Your family's server, or without one the server of the person who makes this app. It asks the United States food database for foods it does not know yet. Common foods come with the app and are not sent. | The names of the foods. The server keeps what it learns about a food, not who asked. | Settings, Adding recipes, Calories and nutrition |
| You get a recipe from a link | That website or app, and for a pin, the page it leads to | An ordinary request for the page. On a phone, your family's server, or without a family the server the web version came from, asks for the page and passes it to you without keeping it. | Do not use it |
| You get a recipe from a post or video, and are in a family on a server | That server, and an AI model that Cloudflare runs for it | The words of that post, or the sound of a video you choose. When a Facebook or Instagram post has no recipe in its words, Recipe Box listens to the video of that post in the same way. It is used to read the recipe and is not kept by the server. Your other recipes are not sent. | Leave the family, or type the recipe yourself |
| You translate a recipe, and are in a family on a server | That server, and an AI model that Cloudflare runs for it | The words of that recipe: its name, ingredients, directions and notes. Not who it is from, its pictures or your other recipes. The server does not keep them. The window says so before you press Translate. | Do not use it |
| You translate a recipe without a family server, or the server cannot do it right then | Nowhere, if your browser can translate by itself. Edge and Chrome on a computer often can. The first time, the browser downloads the language from its maker, as it does for its own pages. | Your device translates the words. The recipe is not sent. | Do not use it |
| Your family's server has a helper that reads posts, and you save a link to one | Your family's server, the computer the helper runs on, and the app the post is on | The link. The page comes back the same way, and is deleted from the server once your phone has it, or after 4 days. A link that could not be sent yet waits for up to 30 days. | Do not use links from those apps, or ask the person who runs the server to remove the helper |
| You choose screenshots of a post | Nowhere | Your own device reads the words in them. The pictures are not sent or kept. | Do not use it |
| You get a recipe from a photo | Nowhere, if your own device can read it. If it cannot, as with handwriting, or if you press Try the server, and you are in a family on a server: that server, and an AI model that Cloudflare runs for it | The photos you chose for that recipe, made smaller and without the place and time a phone hides in them. They are used to read the recipe, and the server does not keep them. If you leave "Keep the photo with the recipe" checked, the photo is also saved as a picture of the recipe, and is shared wherever you share the recipe. | Leave the family, or type the recipe yourself |
| You join or create a family | The server or shared folder that family uses | Your name in the family, a number that stands for you on all your devices, and the recipes, pictures, scores and notes you share | Do not join, or uncheck a recipe |
| You have cookbooks, styles or a shopping list, and are in a family on a server | That family's server | Those things, so they are also on your phone. Nobody else in the family can see them, except a style you share. | Use a shared folder instead of a server |
| You choose notifications for timers on a phone | The family's server, and the company behind your browser (Apple, Google or Mozilla) | When the timer ends and its name. The name is locked so that company cannot read it. The server forgets it afterward. | Choose another way for timers to ring |
| You press Send in Send feedback | The person who makes this app, through that person's server and an email service (Resend). If you are in a family, your family's server passes it on. The app first looks in this project on GitHub for where to send it. If it cannot be sent, it waits on your computer. | What you typed, a picture and the recipe that is open if you leave those checked, your email address if you type it to get an answer, and your name and family, if you have filled those in. Also what helps to fix a problem: which screen was open, the version, the kind of device and its language and time zone, the window size, your settings, how many recipes there are, how your families are connected, the last 20 buttons you pressed (never what you typed), and the last errors with the place in the program where they happened, which can include a link you tried. On a computer, also the free space and the end of the file where Recipe Box writes down its own problems. The window shows all of it before you send. Never what is in your other recipes. | Do not press Send |
| A link you gave Recipe Box does not become a recipe | The person who makes this app, through that person's server and an email service (Resend). On a phone, your family's server passes it on. | The link, without the parts that can say who shared it, what went wrong, the words of that page or post, the version, and whether it was a phone or a computer. Not your name, your family or your recipes. It is deleted from that server after 60 days. | Settings, Help, Links that do not work |
| You press Report that it was read wrong, or Report this link | The same person, in the same way. | The link, what Recipe Box said about it, the words it could read there, the recipe it made of them, the version and the kind of device, whether your server's helper is on, and your name and family, if you have filled those in. | Do not press it |
| You press the Save button in your browser | Only Recipe Box, on your computer or in your browser | The address, title and words of the page you are looking at, or just the words you selected. A post is then read like any other link. Nothing is taken from a page until you press it. | Do not add the button |
| You choose Write it in Gmail | Google | The invitation you are sending | Copy the invitation instead |

**Families.** Each family lives on a server or in a folder that belongs to someone you know, not to this project. Whoever runs a server can read what is on it. See the README for how that works.

**What the person who runs a server sees.** The names of the families and the people in them, how many recipes each has, the last day each person used it, and roughly how many requests there are. They are shown these numbers in the app, and not the recipes, but whoever runs a server can read its database.

**On a phone.** The web version comes from your family's own server and talks only to it. It also keeps your timers. It keeps your recipes in that browser, along with one cookie that holds your sign-in. Signing out removes them.

**Pictures.** They are made smaller before they are saved, and the hidden details that phones add, such as the place and time, are removed.

**Looking for old recipes** only reads files on your computer. Nothing it finds is sent anywhere.

**Removing it.** Uninstalling Recipe Box leaves your recipes where they are. Delete the Recipe Box folder to remove them too.

Other privacy policies: [GitHub](https://docs.github.com/site-policy/privacy-policies/github-general-privacy-statement), [Cloudflare](https://www.cloudflare.com/privacypolicy/), [Discord](https://discord.com/privacy).

Questions: [open an issue](https://github.com/TristanG115/recipe-box/issues).
