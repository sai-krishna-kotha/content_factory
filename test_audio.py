import requests

# Using triple quotes (""") lets you paste raw text with newlines and double quotes safely!
transcript = """
Imagine being locked inside a prison.

No bars.
No chains.
No guards.

Yet you can't escape.

Not because someone locked you in...

...but because you believe you can't leave.

The world's strongest prison isn't built with steel.

It's built with fear.

Every day, millions of people wake up inside this invisible prison.

Some call it self-doubt.

Others call it fear of failure.

Most never even realize they're trapped.

This is the story of one man who finally found the exit.


There was once a young man named Ethan.

He wasn't poor.

He wasn't unlucky.

He wasn't unintelligent.

But every dream he had died before it even began.

Whenever he wanted to start a business...

A voice whispered...

"What if you fail?"

Whenever he wanted to speak in public...

"What if everyone laughs?"

Whenever he wanted to apply for a better job...

"You're not good enough."

Year after year...

He stayed exactly where he was.

Not because life stopped him.

Because his own mind did.



One afternoon...

While walking through an old town...

Ethan noticed something strange.

An old elephant stood quietly beside the road.

Its enormous body was tied with nothing more than a thin rope around one leg.

Ethan couldn't believe it.

"This elephant could break free in one second."

So why didn't it?

The old trainer smiled.

"When it was young, this same rope was strong enough to hold it."

"It tried to escape hundreds of times."

"It failed."

"Eventually..."

"It stopped trying."

"Now it's powerful enough to break the rope..."

"...but it still believes it can't."

Ethan froze.

He suddenly realized...

He wasn't looking at the elephant anymore.

He was looking at himself.



That evening...

Ethan met an old gardener sitting alone beneath a large tree.

The gardener asked...

"Why do you look so troubled?"

Ethan told him everything.

His dreams.

His fears.

His failures.

The old man listened quietly.

Then he handed Ethan a small seed.

"What do you see?"

"A seed."

"No."

"I see a forest."

Ethan looked confused.

The old man smiled.

"Everything begins as something small."

"But most people judge themselves before they've had the chance to grow."

"Fear convinces them they are only seeds."

"They never stay long enough to become trees."

Then the gardener said something Ethan would never forget.

"The prison isn't outside you."

"It's the story you keep telling yourself."


The next morning...

Nothing around Ethan had changed.

The same house.

The same job.

The same problems.

But he made one decision.

Whenever fear said...

"You can't."

He would ask...

"Says who?"

He started applying for jobs.

He spoke up during meetings.

He exercised even when he didn't feel like it.

He read every day.

He failed.

Again.

And again.

But something unexpected happened.

Every small action weakened the invisible walls.

Not because success came immediately...

But because every action proved his fears weren't facts.

Slowly...

The prison disappeared.

Not overnight.

But one decision at a time.



Most prisons lock people inside.

This one convinces people never to leave.

The greatest opportunities...

The strongest relationships...

The happiest lives...

Are often waiting just outside the walls we imagine.

Fear will always speak.

Doubt will always exist.

The question isn't whether you'll hear them.

The question is...

Will you obey them?

Because the door has been open all along.

You only have to walk through it.


If this story made you stop and think...

Don't let it become just another video you watched.

Let it become the moment you decided to take one small step toward the life you've always wanted.

If you enjoy powerful stories that help you grow, think differently, and become your best self, subscribe to the channel and join us on this journey.

Remember...

The strongest prison has no walls.

And the key to freedom has always been in your hands.

See you in the next story.


"""

url = "http://localhost:8000/api/v1/audio/generate-full"
payload = {
    "transcript": transcript.strip(),
    "voice": "am_liam"
}

print("Sending 5-minute script to Kokoro API...")
print("This will take a few moments. Do not close the window...")

# Python's requests library automatically handles all the JSON formatting/escaping!
response = requests.post(url, json=payload)

if response.status_code == 200:
    print("\n✅ SUCCESS!")
    print(response.json())
else:
    print(f"\n❌ ERROR {response.status_code}:")
    print(response.text)