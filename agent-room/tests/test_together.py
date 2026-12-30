import threading
import unittest

from agentroom.agents import Result
from agentroom.room import Room
from tests.test_room import RoomCase


class Waits:
    runs_commands = uses_web = False

    def __init__(self, barrier):
        self.barrier = barrier

    def run(self, prompt, session, write, cwd, emit, cancel):
        try:
            self.barrier.wait(3)  # passes only if both are running at once
        except threading.BrokenBarrierError:
            return Result(error="ran alone")
        return Result(text="hi")


class TogetherTests(RoomCase):
    def talk(self, together, **more):
        barrier = threading.Barrier(2)
        room = Room(self.ws, self.state, {a: Waits(barrier) for a in ("claude", "chatgpt")})
        room.chat("hello", together=together, **more)
        self.assertTrue(room.wait(20))
        return [m["text"] for m in room.snapshot()["messages"]][-2:]

    def test_side_by_side_only_for_plain_talk(self):
        self.assertEqual(self.talk(True), ["hi", "hi"])
        self.assertIn("ran alone", " ".join(self.talk(False)))
        self.assertIn("ran alone", " ".join(self.talk(True, write=True)))


if __name__ == "__main__":
    unittest.main()
