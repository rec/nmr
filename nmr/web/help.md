# nmr

The page starts in **Clock** when the URL has no mode. Click the underlined title
to cycle through **Clock**, **Count**, and **Name**. The page keeps its layout as you change
modes. Long values scroll inside their regions.

## Name

Edit the true name to display its object. In the name editor,
Space accepts the suggested word, Left/Right move through completions, and Up/Down
choose suggestions. Paste a complete name to load it.
Use the CLI's encode operation to turn a date, coordinate or melody into a
truename. The browser opens the resulting words in Name mode.

## Type

Use the menu at the top left to choose **All types** or a specific Type.
A selected Type supplies the prefix, so the truename field shows just the
words. Changing Type in Count preserves its number. In Name, the same words
can identify a different object. For a pasted name, select All types or the
matching type. Finite types wrap.

## Count and Clock

Count shows the current integer index's truename below the number. It plays, waits the
Delay between tunes (s), and increments continuously, including while muted.
Set the increment in Settings.
The delay defaults to two seconds and is shared with Clock. Clock generates its
index from Time or DateTime and decodes it within the selected Type, or globally.
Clock plays the first tune immediately, lets it finish, waits the shared delay,
then plays the tune for the next new whole second. The display keeps updating
each second. Time only and Display UTC are in Settings.
Entering Clock selects All types. The current index's truename appears above
the date and time. Click the truename to open its page. You can
select a specific Type afterward.
All types follows the catalogue's numeric ordering. Some types occur more
often, and music selects only some readings because each phrase finishes first.

## Playback

The speaker button toggles mute and starts muted. The music keeps progressing
and the score highlights notes while muted. In Count and Name, the music area
also shows the tune's name and playback status.
A wrapped object's canonical name can differ from the name used for music.
In Clock with Chord selected, the object shows the chord and the lower score
shows the melody that plays. Press a chord to hear it over the current tune.
It sounds for at least one beat and sustains while held.
The notes stay highlighted while the displayed chord is sounding.
Changing mode or Type lets the current tune finish.
Clicking the tune score again fades out the current playback as it restarts.
Replay fade in Settings defaults to 30 ms. Set it to 0 for an immediate stop.
Choose **Skip current tune**
in Settings to end a long phrase, including a silent preview. Unmuting during
a silent preview enables sound for the next tune. Keep last played music controls
whether the last name and score remain visible after playback.

Settings also contains volume, root, position, time signature, and highlight color.
The play/pause icon to the left of mute freezes Clock, Count, and their audio.
It starts running. Resume catches Clock up to the current time and continues
Count from its paused number. It is hidden in Name mode. Mute stays independent.
Evolve is on by default. It shifts the mix of odd and even harmonics over a
12-second cycle, even during held notes. The fundamental and overall harmonic
energy stay steady instead of fading the bright part of the sound in and out.
Slower changes move the stereo position and a quiet short echo across tunes.
Note timings and volume envelopes stay the
same; the echo adds a short tail. Switch Evolve off for a fixed triangle-like tone.
## Sharing

To share a fixed value from Clock, click the truename and copy the page address.
In Count, copy **Object name** when it appears or the truename below the count.
Include the type as a prefix if you selected a specific Type. Truenames are
reversible, including names for private phone numbers or locations. Copy the address bar to share a
view. Opening or reloading that link sends its query
to the host. Conversion runs locally after the browser downloads its runtime.
The installed CLI can decode offline.
