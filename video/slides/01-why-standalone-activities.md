<!-- .slide: class="bg-title1" data-presenter-name="Angela Zhou" data-presenter-title="Senior Developer Advocate, Temporal" -->
## Lost in the queue
# Why your reset email never arrived

Note:

Have you ever clicked Forgot Password, and the email just never showed up? So you click it again. A few minutes later, two different reset emails arrive, each with its own link, and the one in the first email doesn't work anymore.

---

<!-- .slide: class="headshot" -->
## Behind the button

![](images/headshot.png)

Note:

Behind that button, the app usually doesn't send the email right away. It puts a job on a queue, something like "send Amy a reset email," and a Worker sends it a moment later. If the email provider is down, or the Worker restarts halfway through, that job can get stuck or just disappear, and nobody can tell you what happened to it. That's why you end up clicking again, and now two jobs send two different links.

---

<!-- .slide: class="bg-title2" data-bumper="devrel-logo-reveal" -->
# Where Did That Email Go?
### Why Standalone Activities matter

---

![](images/01-why-standalone-activities/sprawl-1.svg) <!-- .element: data-morph="sprawl" -->

Note:

Here's that setup: our app, a queue, and a Worker that calls the email provider.

---

![](images/01-why-standalone-activities/analogy-1.svg) <!-- .element: data-morph="analogy" -->

Note:

Putting a job on that queue is like dropping a letter in a mailbox.

---

![](images/01-why-standalone-activities/analogy-2.svg) <!-- .element: data-morph="analogy" -->

Note:

Once it's through the slot, it's hard to find out what happened to it.

---

![](images/01-why-standalone-activities/sprawl-2.svg) <!-- .element: data-morph="sprawl" -->

Note:

To find out where jobs are, and keep them from disappearing, teams keep adding pieces: retry logic,

---

![](images/01-why-standalone-activities/sprawl-3.svg) <!-- .element: data-morph="sprawl" -->

Note:

a status table,

---

![](images/01-why-standalone-activities/sprawl-4.svg) <!-- .element: data-morph="sprawl" -->

Note:

a scheduler,

---

![](images/01-why-standalone-activities/sprawl-5.svg) <!-- .element: data-morph="sprawl" -->

Note:

a dead-letter queue for jobs that keep failing,

---

![](images/01-why-standalone-activities/sprawl-6.svg) <!-- .element: data-morph="sprawl" -->

Note:

and a dashboard to watch it all. Now we're running eight things to send one email.

---

![](images/01-why-standalone-activities/sprawl-7.svg) <!-- .element: data-morph="sprawl" data-morph-duration="1800" -->

Note:

Standalone Activities fold all of that into Temporal.

---

![](images/01-why-standalone-activities/sprawl-8.svg) <!-- .element: data-morph="sprawl" -->

Note:

An Activity is a function that might fail, like calling an email provider, so Temporal retries it for us.

---

![](images/01-why-standalone-activities/sprawl-9.svg) <!-- .element: data-morph="sprawl" -->

Note:

A Standalone Activity is one we start directly from our app. Temporal saves the job before any Worker picks it up and keeps its status and result where we can look them up.

---

![](images/01-why-standalone-activities/analogy-3.svg) <!-- .element: data-morph="analogy" -->

Note:

Compared to that mailbox, it's more like a package with a tracking number.

---

![](images/01-why-standalone-activities/analogy-4.svg) <!-- .element: data-morph="analogy" -->

Note:

We can look it up any time,

---

![](images/01-why-standalone-activities/analogy-5.svg) <!-- .element: data-morph="analogy" -->

Note:

and if nobody's home, the carrier tries again.

---

<div class="r-stack">

![](images/01-why-standalone-activities/job.svg)

![](images/01-why-standalone-activities/job-ring-1.svg) <!-- .element: class="fragment" -->

![](images/01-why-standalone-activities/job-ring-2.svg) <!-- .element: class="fragment" -->

![](images/01-why-standalone-activities/job-ring-3.svg) <!-- .element: class="fragment" -->

![](images/01-why-standalone-activities/job-ring-4.svg) <!-- .element: class="fragment" -->

</div>

Note:

Starting a Standalone Activity is a single call on the Temporal Client, and it works the same way in every SDK. We give it [Animate] the function to run, here send_email, along with its input, [Animate] an ID so we can find the job later, [Animate] a Task Queue that decides which Workers pick it up, and [Animate] a timeout for each attempt.

---

![](images/01-why-standalone-activities/ui-list.svg) <!-- .element: data-morph="list" -->

Note:

Every job shows up in the Temporal Web UI. I started a few of these before recording. Let's open one that's still running.

---

![](images/01-why-standalone-activities/ui-retrying-1.svg) <!-- .element: data-morph="retry" -->

Note:

This is Amy's reset email, and our email provider is down.

---

![](images/01-why-standalone-activities/ui-retrying-2.svg) <!-- .element: data-morph="retry" -->

Note:

Temporal is on attempt six and will try again in 32 seconds, waiting a bit longer after each failure. That all comes from the job's retry policy, so we didn't write any retry code.

---

![](images/01-why-standalone-activities/ui-retrying-3.svg) <!-- .element: data-morph="retry" -->

Note:

And here's why the last attempt failed: the provider returned a 503.

---

![](images/01-why-standalone-activities/ui-completed.svg) <!-- .element: data-morph="completed" -->

Note:

When it recovers, the next attempt goes through and this page says Completed.

---

![](images/01-why-standalone-activities/dedup-1.svg) <!-- .element: data-morph="dedup" -->

Note:

Remember clicking Forgot Password twice at the start? The first click starts a job with the ID reset-email-u_1046.

---

![](images/01-why-standalone-activities/dedup-2.svg) <!-- .element: data-morph="dedup" -->

Note:

The second click tries to start a job with the same ID. That job's still running, so Temporal doesn't start another one, and Amy doesn't get a second reset link.

---

![](images/01-why-standalone-activities/callers-1.svg) <!-- .element: data-morph="callers" -->

Note:

Right now, send_email is a job our app starts on its own.

---

![](images/01-why-standalone-activities/callers-2.svg) <!-- .element: data-morph="callers" -->

Note:

If password resets later need more steps, like checking for suspicious activity first, send_email can become a step in a Workflow, Temporal's way of running several steps in order, and we don't have to change its code at all.

---

<!-- .slide: class="headshot" -->
## So where did that email go?

![](images/headshot.png)

Note:

So where did Amy's first email go? With a Standalone Activity, we can open the job and see. To try this yourself, check out the hands-on tutorial linked in the video, Build a Job Queue with Standalone Activities. Thanks for watching.

---

<!-- .slide: class="bg-title1 thanks" data-bumper="devrel-logo-reveal" -->
# Thanks for watching
