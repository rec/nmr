/* Use a monotonic clock for relative waits, including very long muted tunes. */
export class PlaybackWait {
  constructor(done, duration, schedule = (callback, delay) => setTimeout(callback, delay), cancel = (timer) => clearTimeout(timer)) {
    this.done = done;
    this.duration = duration;
    this.remaining = duration;
    this.schedule = schedule;
    this.cancelTimer = cancel;
    this.timer = null;
    this.generation = 0;
  }
  get elapsed() {
    const remaining = this.timer === null ? this.remaining : Math.max(0, this.deadline - performance.now());
    return this.duration - remaining;
  }
  resume() {
    if (this.timer !== null || !this.done) return;
    const generation = ++this.generation;
    this.deadline = performance.now() + this.remaining;
    const chunk = Math.min(this.remaining, 2147483647);
    const finish = () => {
      if (generation !== this.generation) return;
      this.timer = null;
      this.remaining = Math.min(this.remaining - chunk, this.deadline - performance.now());
      if (this.remaining > 0) this.resume();
      else this.finish();
    };
    this.timer = this.schedule(finish, chunk);
  }
  pause() {
    if (this.timer === null) return;
    this.generation++;
    this.cancelTimer(this.timer);
    this.timer = null;
    this.remaining = Math.max(0, this.deadline - performance.now());
  }
  finish() {
    this.pause();
    const done = this.done;
    this.done = null;
    done?.();
  }
}

/* Mode changes stop the runner; transport pause retains its next iteration. */
export class CountRunner {
  constructor(play, advance, onError, delay = () => 2000, schedule, cancel) {
    this.play = play;
    this.advance = advance;
    this.onError = onError;
    this.schedule = schedule;
    this.cancel = cancel;
    this.delay = delay;
    this.running = false;
    this.playing = null;
    this.timer = null;
    this.advanceNext = true;
    this.paused = false;
    this.generation = 0;
  }
  start() {
    if (this.running) return;
    this.running = true;
    if (this.playing) this.advanceNext = false;
    else {
      this.advanceNext = true;
      this.step();
    }
  }
  stop() {
    this.running = false;
    this.generation++;
    this.timer?.pause();
    this.timer = null;
    this.paused = false;
  }
  pause() {
    this.paused = true;
    this.timer?.pause();
  }
  resume() {
    this.paused = false;
    this.timer?.resume();
  }
  step() {
    const generation = this.generation;
    this.playing = Promise.resolve().then(() => generation === this.generation ? this.play() : undefined);
    this.playing.catch((error) => {
      if (generation === this.generation) this.onError(error);
    }).then(() => {
      this.playing = null;
      if (!this.running) return;
      const next = () => {
        this.timer = null;
        if (!this.running) return;
        if (this.advanceNext) this.advance();
        this.advanceNext = true;
        this.step();
      };
      this.timer = new PlaybackWait(next, this.delay(), this.schedule, this.cancel);
      if (!this.paused) this.timer.resume();
    });
  }
}
