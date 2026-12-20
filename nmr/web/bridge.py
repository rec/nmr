"""Browser bridge. This file is evaluated by Pyodide, never a second codec."""

import json
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel

from nmr import recognition
from nmr.nmr import Nmr, unmark_truename
from nmr.types.chord import Chord, parse_pitches
from nmr.types.integer import parse_integer
from nmr.types.tune import Tune, playback_seconds, validate_pitches
from nmr.web.music_notation import TimeSignature, score_events
from nmr.web.value_display import ValueAction, change_value, display_value


class Settings(BaseModel, frozen=True):
    words: list[str] | None = None
    count: int | None = None
    case_sensitive: bool = False
    center_on_zoot: bool = True


class Request(BaseModel, frozen=True):
    operation: Literal["encode", "decode", "browse"]
    value: str
    type_name: str = ""
    scope: str | None = None
    vocabulary: str | None = None


class Preview(BaseModel, frozen=True):
    value: str
    root: int = 60
    bpm: int = 120
    tie: int | None = None
    position: Literal["start", "middle", "end"] = "middle"
    time_signature: TimeSignature = TimeSignature()


class ItemPreview(Request, frozen=True):
    absolute: bool = False
    root: int = 60
    bpm: int = 120
    position: Literal["start", "middle", "end"] = "middle"


class TruenamePreview(Preview, frozen=True):
    absolute: bool = False
    melody: bool = False


class DisplayRequest(BaseModel, frozen=True):
    value: str
    type_name: str = ""
    root: int = 53
    position: Literal["start", "middle", "end"] = "middle"
    time_signature: TimeSignature = TimeSignature()

    def display(self, kind: str, value: str) -> dict[str, object]:
        return display_value(kind, value, self.time_signature, self.root, self.position)


class RecognitionRequest(DisplayRequest, frozen=True):
    mode: Literal["description", "truename"] = "description"


class CountRequest(DisplayRequest, frozen=True):
    source_type: str = ""
    source_value: str = ""


class CountActionRequest(ValueAction, frozen=True):
    value: str
    type_name: str = ""


class ItemActionRequest(ValueAction, frozen=True):
    value: str
    type_name: str
    scope: str = ""


_engine = Nmr()


def configure(settings_json: str) -> str:
    global _engine
    settings = Settings.model_validate_json(settings_json)
    engine = Nmr(
        settings.words,
        settings.count,
        not settings.case_sensitive,
        center_on_zoot=settings.center_on_zoot,
    )
    info = {
        "types": engine.types(),
        "identifier": engine.identifier,
        "words": engine.words,
        "article_variants": engine.article_variants,
        "count": engine.count,
    }
    _engine = engine
    return json.dumps(info, ensure_ascii=False)


def convert(request_json: str) -> str:
    request = Request.model_validate_json(request_json)
    if request.operation == "encode":
        result = _engine.encode(request.value, request.type_name, request.scope)
    else:
        result = _engine.decode(
            request.value, request.operation == "browse", request.vocabulary
        )
    return result.model_dump_json()


def count(request_json: str) -> str:
    request = CountRequest.model_validate_json(request_json)
    index = (
        _engine.value_index(
            _engine.find_type(request.source_type)[2], request.source_value
        )
        if request.source_type
        else parse_integer(request.value)
    )
    truename = " ".join(_engine.to_truename(index))
    if request.type_name:
        _, _, codec = _engine.find_type(request.type_name)
        truename = codec.label + ":" + truename
    result: dict[str, object] = {
        "index": format(Decimal(index), "f"),
        "truename": truename,
        "display": None,
    }
    try:
        decoded = _engine.decode(truename, browse=True)
    except ValueError as error:
        result["browse_error"] = str(error)
    else:
        result["browsed"] = decoded.model_dump()
        result["display"] = request.display(decoded.type, decoded.value)
    return json.dumps(result)


def count_action(request_json: str) -> str:
    request = CountActionRequest.model_validate_json(request_json)
    truename = " ".join(_engine.to_truename(parse_integer(request.value)))
    if request.type_name:
        _, _, codec = _engine.find_type(request.type_name)
        truename = codec.label + ":" + truename
    source = _engine.decode(truename, browse=True)
    value = change_value(source.type, source.value, request)
    result = _engine.encode(value, source.type, scope=request.type_name or "")
    index = _engine.truename_index(result.truename, not bool(request.type_name))
    return json.dumps({"index": format(Decimal(index), "f")})


def value_action(request_json: str) -> str:
    request = ItemActionRequest.model_validate_json(request_json)
    value = change_value(request.type_name, request.value, request)
    return _engine.encode(value, request.type_name, request.scope).model_dump_json()


def preview(request_json: str) -> str:
    request = Preview.model_validate_json(request_json)
    tune = Tune.from_text(request.value)
    if request.tie is not None:
        tune = tune.tie(request.tie)
    return json.dumps(render_tune(tune, request.root, request.bpm, request.position))


def preview_item(request_json: str) -> str:
    request = ItemPreview.model_validate_json(request_json)
    if request.vocabulary is not None and request.vocabulary != _engine.identifier:
        raise ValueError("Vocabulary identifier does not match the selected list")
    truename = (
        _engine.encode(request.value, request.type_name, request.scope).truename
        if request.operation == "encode"
        else request.value
    )
    tune = _engine.to_tune(truename, request.absolute, request.operation == "browse")
    return json.dumps(render_tune(tune, request.root, request.bpm, request.position))


def render_tune(
    tune: Tune,
    root: int,
    bpm: int,
    position: Literal["start", "middle", "end"],
    meter: TimeSignature | None = None,
) -> dict[str, object]:
    events = tune.exact_events(root, position)
    result: dict[str, object] = {
        "value": tune.text(),
        "notes": [
            {"step": str(i.step), "duration": str(i.duration), "gap": str(i.gap)}
            for i in tune.notes
        ],
        "events": [
            {"pitch": str(i.pitch), "onset": str(i.onset), "duration": str(i.duration)}
            for i in events
        ],
    }
    try:
        validate_pitches(events)
    except ValueError as error:
        result["playback_error"] = str(error)
        if meter:
            result["score_error"] = str(error)
        return result
    try:
        result["playback"] = playback_seconds(events, bpm)
    except ValueError as error:
        result["playback_error"] = str(error)
    if meter:
        try:
            result["score"] = score_events(events, meter)
        except ValueError as error:
            result["score_error"] = str(error)
    return result


def recognize(request_json: str) -> str:
    request = RecognitionRequest.model_validate_json(request_json)
    if request.type_name and request.mode == "description":
        result = _engine.encode(request.value, request.type_name, request.type_name)
        return json.dumps(
            {
                "truename": result.truename,
                "full_truename": _engine.encode(result.value, result.type, "").truename,
                "browsed": result.model_dump(),
                "display": request.display(result.type, result.value),
            }
        )
    if request.mode == "truename":
        response: dict[str, object] = {"kind": "truename", "truename": None}
        if request.value.strip():
            try:
                value = request.value
                if request.type_name:
                    _, slots, codec = _engine.find_type(request.type_name)
                    bare, marked = unmark_truename(value)
                    prefix, colon, _ = bare.rpartition(":")
                    if colon or marked:
                        if _engine.root.lookup(prefix.casefold())[1] != slots:
                            raise ValueError(
                                f"Name prefix conflicts with {codec.label}"
                            )
                    else:
                        value = codec.label + ":" + bare
                result = _engine.decode(value, browse=True)
                response["index"] = format(Decimal(_engine.truename_index(value)), "f")
                response["browsed"] = result.model_dump()
                response["display"] = request.display(result.type, result.value)
                response["truename"] = value
            except ValueError as error:
                response["browse_error"] = str(error)
    else:
        description = recognition.describe_input(request.value, _engine)
        response = description.model_dump()
        response["full_truename"] = None
        if description.truename:
            response["full_truename"] = " ".join(
                _engine.to_truename(_engine.truename_index(description.truename))
            )
            result = _engine.decode(str(response["full_truename"]), browse=True)
            response["browsed"] = result.model_dump()
            response["display"] = request.display(result.type, result.value)
    return json.dumps(response)


def preview_truename(request_json: str) -> str:
    request = TruenamePreview.model_validate_json(request_json)
    index = _engine.truename_index(request.value, request.absolute)
    prefix = request.value.rpartition(":")[0].rsplit(":", 1)[-1].casefold()
    if not request.absolute and not request.melody and prefix == Chord.label:
        value = Chord.index_to_str(index)
        pitches = parse_pitches(value)
        display = display_value("chord", value, request.time_signature)
        result: dict[str, object] = {"value": value}
        if "score" in display:
            result["score"] = display["score"]
        else:
            result["score_error"] = display["error"]
        if not 20 <= request.bpm <= 400:
            result["playback_error"] = "Choose a playback tempo from 20 to 400 BPM"
        elif pitches[0] < 0 or pitches[-1] > 127:
            result["playback_error"] = (
                "Chord pitches are outside the MIDI preview range (0–127)"
            )
        else:
            result["playback"] = [
                {
                    "pitch": i,
                    "onset": 0,
                    "duration": 60 / request.bpm,
                    "gain": 1 / len(pitches),
                }
                for i in pitches
            ]
        return json.dumps(result)
    tune = Tune.from_index(index)
    return json.dumps(
        render_tune(
            tune, request.root, request.bpm, request.position, request.time_signature
        )
    )
