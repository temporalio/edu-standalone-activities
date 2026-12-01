<!-- .slide: class="bg-title1" data-presenter-name="Angela Zhou" data-presenter-title="Senior Developer Advocate, Temporal" -->
## Lost in the queue
# Why your reset email never arrived

Note:

Have you ever clicked Forgot Password, and the email just never showed up? So you click it again. A few minutes later, both emails arrive at once, and the link in the first one doesn't work anymore.

---

<!-- .slide: class="headshot" -->
## Behind the button

![](images/headshot.png)

Note:

Behind that button, the app usually doesn't send the email right away. It puts a job on a queue, something like "send Amy a reset email," and a Worker sends it a moment later. If the email provider is down, or the Worker restarts halfway through, that job can just disappear, and nobody can tell you what happened to it.

---

<!-- .slide: class="bg-title2" data-bumper="devrel-logo-reveal" -->
# Where Did That Email Go?
### Why Standalone Activities matter

---

![](images/01-why-standalone-activities/sprawl-1.svg) <!-- .element: data-morph="sprawl" -->

Note:

Here's that setup: our app, a queue, and a Worker that calls the email provider.

---

![](images/01-why-standalone-activities/sprawl-2.svg) <!-- .element: data-morph="sprawl" -->

Note:

To keep jobs from disappearing, teams keep adding pieces: retry logic, a status table, a scheduler, a dead-letter queue for jobs that keep failing, and a dashboard to watch it all. Now we're running eight things to send one email.

---

![](images/01-why-standalone-activities/sprawl-3.svg) <!-- .element: data-morph="sprawl" data-morph-duration="1800" -->

Note:

Standalone Activities fold all of that into Temporal. If you've used Temporal, you know Activities have always had retries and timeouts, but they used to need a Workflow around them. A Standalone Activity is one we start directly from our app. Temporal saves the job before any Worker picks it up, retries it when it fails, and keeps its status and result where we can look them up.

---

![](images/01-why-standalone-activities/analogy-1.svg) <!-- .element: data-morph="analogy" -->

Note:

Putting a job on a plain queue is like dropping a letter in a mailbox. Once it's through the slot, we can't ask where it is.

---

![](images/01-why-standalone-activities/analogy-2.svg) <!-- .element: data-morph="analogy" -->

Note:

A Standalone Activity is more like a package with a tracking number. We can look it up any time, and if nobody's home, the carrier tries again.

---

<!-- .slide: class="stack" -->

![](images/01-why-standalone-activities/job.svg)

![](images/01-why-standalone-activities/job-ring-1.svg) <!-- .element: class="fragment" -->

![](images/01-why-standalone-activities/job-ring-2.svg) <!-- .element: class="fragment" -->

![](images/01-why-standalone-activities/job-ring-3.svg) <!-- .element: class="fragment" -->

![](images/01-why-standalone-activities/job-ring-4.svg) <!-- .element: class="fragment" -->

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

The second click tries to start a job with the same ID. That job's still running, so Temporal doesn't start another one, and Amy gets one email. One catch: if a Worker goes down right after the email is sent, a retry can send it again, so it's worth giving the provider an idempotency key, a unique value it uses to spot repeats.

---

![](images/01-why-standalone-activities/callers-1.svg) <!-- .element: data-morph="callers" -->

Note:

Right now, send_email is a job our app starts on its own.

---

![](images/01-why-standalone-activities/callers-2.svg) <!-- .element: data-morph="callers" -->

Note:

If password resets later need more steps, like checking for suspicious activity first, send_email can become a step in a Workflow, and we don't have to change its code at all.

---

<!-- .slide: class="headshot" -->
## So where did that email go?

![](images/headshot.png)

Note:

So where did Amy's first email go? With a Standalone Activity, we can open the job and see. To try this yourself, check out the hands-on tutorial linked in the video, Build a Job Queue with Standalone Activities. Thanks for watching.

---

<!-- .slide: class="bg-title1 thanks" data-bumper="devrel-logo-reveal" -->
# Thanks for watching
