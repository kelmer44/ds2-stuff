/* ScummVM - Graphic Adventure Engine
 *
 * ScummVM is the legal property of its developers, whose names
 * are too numerous to list here. Please refer to the COPYRIGHT
 * file distributed with this source distribution.
 *
 * This program is free software: you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation, either version 3 of the License, or
 * (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with this program.  If not, see <http://www.gnu.org/licenses/>.
 *
 */

// Trace-compare driver: ScummVM's null platform layer with a virtual clock, scripted mouse input and state dumps.
// Kept outside the engine tree; re/harness/build.sh copies it over backends/platform/null/null.cpp in a build copy.
// Environment: DS2_SCRIPT (commands, one per line), DS2_OUT (JSON lines, default stdout), DS2_LIMIT (virtual seconds).
#define FORBIDDEN_SYMBOL_ALLOW_ALL
#include <cstdio>
#include <cstdlib>
#include <set>
#include <string>
#include <vector>
#include <time.h>
#ifdef POSIX
#include <sys/time.h>
#include <unistd.h>
#include <signal.h>
// sighandler_t is a GNU extension exposed when _GNU_SOURCE is defined
#ifndef _GNU_SOURCE
typedef void (*sighandler_t)(int);
#endif
#elif defined(WIN32)
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#undef main
#endif

// We use some stdio.h functionality here thus we need to allow some
// symbols. Alternatively, we could simply allow everything by defining
// FORBIDDEN_SYMBOL_ALLOW_ALL

#include "common/scummsys.h"

#if defined(USE_NULL_DRIVER)
#include "common/events.h"

#include "backends/modular-backend.h"
#include "backends/mutex/null/null-mutex.h"
#include "base/main.h"

#ifndef NULL_DRIVER_USE_FOR_TEST
#include "backends/saves/default/default-saves.h"
#include "backends/timer/default/default-timer.h"
#include "backends/events/default/default-events.h"
#include "backends/mixer/null/null-mixer.h"
#include "backends/graphics/null/null-graphics.h"
#include "gui/debugger.h"
#endif

#include "common/array.h"
#include "common/file.h"
#include "graphics/cursorman.h"
#include "common/events.h"
#include "common/hashmap.h"
#include "common/hash-str.h"
#include "common/list.h"
#include "common/random.h"
#include "common/str.h"
#include "engines/engine.h"

// Read the engine's state from outside; no engine source is changed
#define private public
#define protected public
#include "engines/darkseed2/darkseed2.h"
#include "engines/darkseed2/variables.h"
#include "engines/darkseed2/resources.h"
#include "engines/darkseed2/sprite.h"
#include "common/frac.h"
#include "engines/darkseed2/events.h"
#include "engines/darkseed2/graphics.h"
#include "engines/darkseed2/room.h"
#include "engines/darkseed2/mike.h"
#include "engines/darkseed2/movie.h"
#include "engines/darkseed2/talk.h"
#include "engines/darkseed2/font.h"
#include "engines/darkseed2/sound.h"
#include "engines/darkseed2/conversation.h"
#include "engines/darkseed2/inter.h"
#include "engines/darkseed2/conversationbox.h"
#include "engines/darkseed2/roomconfig.h"
#include "engines/darkseed2/cursors.h"
#include "engines/darkseed2/inventorybox.h"
#include "engines/darkseed2/inventory.h"
#undef private
#undef protected

// The null graphics keep nothing of the overlay, where ScummVM's dialogs are drawn. Keep it, for the "overlay" command.
class OverlayGraphicsManager : public NullGraphicsManager {
public:
	std::vector<uint16> pixels;

	void clearOverlay() override { pixels.assign(getOverlayWidth() * getOverlayHeight(), 0); }
	void grabOverlay(Graphics::Surface &surface) const override {
		for (int y = 0; y < surface.h && y < getOverlayHeight(); y++)
			memset(surface.getBasePtr(0, y), 0, surface.pitch);
	}
	void copyRectToOverlay(const void *buf, int pitch, int x, int y, int w, int h) override {
		pixels.resize(getOverlayWidth() * getOverlayHeight());
		for (int row = 0; row < h; row++)
			memcpy(&pixels[(y + row) * getOverlayWidth() + x], (const byte *)buf + row * pitch, w * 2);
	}
};

static OverlayGraphicsManager *g_overlay = nullptr;

namespace {

struct Script {
	int barSteps = 0;
	bool barClicked = false, barShot = false;

	// The composed screen as colour indices, with its palette
	static void shot(DarkSeed2::DarkSeed2Engine &vm, const char *path) {
		const ::Graphics::Surface &sf = vm._graphics->_screen.getPaletted();
		FILE *f = fopen(path, "wb");
		fprintf(f, "%d %d\n", sf.w, sf.h);
		fwrite(vm._graphics->_gamePalette.get(), 1, 768, f);
		fwrite(sf.getPixels(), 1, sf.w * sf.h, f);
		fclose(f);
	}

	std::set<std::string> picked;
	std::vector<std::string> preferred;
	int talkCount = 0;
	std::vector<std::string> lines;
	std::vector<Common::Event> queue;
	size_t next = 0;
	uint32 waitUntil = 0;
	uint32 waitRoom = 0;      // A room the script waits to be in (0: none)
	// `watch`: when the picture in a rectangle changes, for a while
	uint32 watchUntil = 0;
	int watchRect[4] = {0, 0, 0, 0};
	uint64 watchLast = 0;
	std::string watchLog;
	uint32 waitRoomUntil = 0; // ...and until when
	uint32 idleSince = 0;
	uint32 lastStep = 0xFFFFFFFF;
	uint32 limit = 1200000;
	FILE *out = stdout;
	bool loaded = false;
	// DS2_FILM=dir: write the composed screen whenever it changes (frame files plus film.txt: index, clock, hash, event)
	std::string filmDir;
	FILE *filmLog = nullptr;
	uint32 filmHash = 0;
	int filmCount = 0;
	int filmChoices = 0;

	// Spoken lines: when the talk manager starts a new line, log its resource ("DRIVER say clock NAME wav|nowav") and the
	// subtitle it shows ("DRIVER subtitle clock TEXT", line feeds as \\u000a)
	int sayTalk = -1;
	DarkSeed2::TalkLine *pickedLine = nullptr;

	static std::string textOf(const DarkSeed2::TextLine &line) {
		return std::string((const char *)line.getText(), line.getLength());
	}

	void talking(DarkSeed2::DarkSeed2Engine &vm, uint32 clock) {
		DarkSeed2::TalkManager &tm = *vm._talkMan;
		if (tm._curTalk == sayTalk)
			return;
		sayTalk = tm._curTalk;
		if (tm._curTalk < 0)
			return;

		DarkSeed2::TalkLine *line = tm._curTalkLine;
		DarkSeed2::ConversationBox &box = vm._graphics->getConversationBox();
		if (!line && box.isActive()) {
			if (box._state == DarkSeed2::ConversationBox::kStatePlayingLine)
				line = pickedLine;
			else if (box._state == DarkSeed2::ConversationBox::kStatePlayingReply && box._curReply < box._nextReplies.size())
				line = box._nextReplies[box._curReply];
		}
		if (!line) {
			fprintf(stderr, "DRIVER say %u ? unknown\n", clock);
			return;
		}
		fprintf(stderr, "DRIVER say %u %s %s\n", clock, escape(line->getResourceName()).c_str(), line->hasWAV() ? "wav" : "nowav");
		if (!tm._txtEnabled || !line->hasTXT())
			return;

		// The same pieces the talk manager puts together for the screen
		std::string text;
		if (const DarkSeed2::TextLine *speaker = line->getSpeaker())
			text = textOf(*speaker) + tm.getSpeakerSeparator();
		text += textOf(line->getTXT());
		fprintf(stderr, "DRIVER subtitle %u %s\n", clock, escape(text.c_str()).c_str());
	}

	static uint32 screenHash(DarkSeed2::DarkSeed2Engine &vm) {
		const ::Graphics::Surface &s = vm._graphics->_screen.getPaletted();
		const byte *pal = vm._graphics->_gamePalette.get();
		uint32 h = 2166136261u;
		for (int i = 0; i < 768; i++)
			h = (h ^ pal[i]) * 16777619u;
		const byte *px = (const byte *)s.getPixels();
		for (int i = 0; i < s.w * s.h; i++)
			h = (h ^ px[i]) * 16777619u;
		return h;
	}

	// The `still` command: wait until the screen has not changed for 2 seconds (at most 30 seconds)
	uint32 stillHash = 0, stillSince = 0, stillStart = 0;

	void film(DarkSeed2::DarkSeed2Engine &vm, uint32 clock, const char *event) {
		const ::Graphics::Surface &s = vm._graphics->_screen.getPaletted();
		const byte *pal = vm._graphics->_gamePalette.get();
		const byte *px = (const byte *)s.getPixels();
		const uint32 h = screenHash(vm);
		if (h == filmHash && !event[0])
			return;
		filmHash = h;
		filmCount++;
		fprintf(filmLog, "%d %u %08x %s T0=%d T1=%d T2=%d M=%d MV=%d MS=%d\n", filmCount, clock, h, event,
		        (int)vm._variables->get("SysTalking0"), (int)vm._variables->get("SysTalking1"),
		        (int)vm._variables->get("SysTalking2"), (int)vm._variables->get("ShowMike"), (int)vm._mike->_shown, (int)!vm._mike->_spriteRef.empty);
		fflush(filmLog);
		char name[512];
		snprintf(name, sizeof(name), "%s/%04d_%u.raw", filmDir.c_str(), filmCount, clock);
		FILE *f = fopen(name, "wb");
		fprintf(f, "%d %d\n", s.w, s.h);
		fwrite(pal, 1, 768, f);
		fwrite(px, 1, s.w * s.h, f);
		fclose(f);
	}

	void load() {
		loaded = true;
		if (const char *o = getenv("DS2_OUT"))
			out = fopen(o, "w");
		if (const char *d = getenv("DS2_FILM")) {
			filmDir = d;
			filmLog = fopen((filmDir + "/film.txt").c_str(), "w");
		}
		if (const char *l = getenv("DS2_LIMIT"))
			limit = (uint32)atoi(l) * 1000;
		FILE *f = getenv("DS2_SCRIPT") ? fopen(getenv("DS2_SCRIPT"), "r") : nullptr;
		if (!f) {
			fputs("driver: no DS2_SCRIPT\n", stderr);
			_exit(2);
		}
		char buf[256];
		while (fgets(buf, sizeof(buf), f)) {
			std::string l(buf);
			while (!l.empty() && (l.back() == '\n' || l.back() == '\r' || l.back() == ' '))
				l.pop_back();
			if (!l.empty() && l[0] != '#')
				lines.push_back(l);
		}
		fclose(f);
	}

	void finish(int code) {
		fflush(out);
		fflush(stdout);
		_exit(code);
	}

	void push(Common::EventType type, int x, int y) {
		Common::Event e;
		e.type = type;
		e.mouse.x = x;
		e.mouse.y = y;
		queue.push_back(e);
	}

	static std::string escape(const Common::String &s) {
		std::string r;
		for (uint i = 0; i < s.size(); i++) {
			const byte c = s[i];
			if (c == '"' || c == '\\')
				r += '\\';
			if (c >= 0x20 && c < 0x7F)
				r += c;
			else {
				char u[8];
				snprintf(u, sizeof(u), "\\u%04x", c);
				r += u;
			}
		}
		return r;
	}

	void dump(DarkSeed2::DarkSeed2Engine &vm, const char *label, uint32 clock) {
		int32 x = 0, y = 0;
		vm._mike->getPosition(x, y);
		fprintf(out, "{\"label\": \"%s\", \"clock\": %u, \"room\": \"%s\", \"mike_x\": %d, \"mike_y\": %d, "
		        "\"inventory_bar\": %d, \"facing\": %d, \"cursor\": %d, \"cursor_active\": %d, \"cursor_name\": \"%s\", \"mike_scale\": %d, \"scale_factors\": [%d, %d, %d], \"steps_per_second\": %d, \"values\": {", label, clock,
		        escape(vm._graphics->getRoom().getName()).c_str(), (int)x, (int)y, (int)vm._graphics->getInventoryBox().isVisible(), (int)vm._mike->getDirection(),
		        (int)vm._events->_cursorMode, (int)vm._events->_cursorActive, vm._cursors->_currentCursor.c_str(), (int)vm._mike->_scale, vm._mike->_scaleFactors[0], vm._mike->_scaleFactors[1],
		        vm._mike->_scaleFactors[2], (int)vm._events->_stepsPerSecond);
		bool first = true;
		const DarkSeed2::Variables::VarMap *maps[2] = { &vm._variables->_variables, &vm._variables->_localVariables };
		for (int m = 0; m < 2; m++)
			for (DarkSeed2::Variables::VarMap::const_iterator it = maps[m]->begin(); it != maps[m]->end(); ++it) {
				fprintf(out, "%s\"%s\": %d", first ? "" : ", ", escape(it->_key).c_str(), it->_value);
				first = false;
			}
		fputs("}}\n", out);
		fflush(out);
	}

	bool idle(DarkSeed2::DarkSeed2Engine &vm) {
		return vm._events->_state == DarkSeed2::Events::kStateRunning && !vm._movie->isPlaying() &&
		       !vm._talkMan->isTalking() && !vm._mike->isBusy() && !vm._graphics->getConversationBox().isActive() &&
		       vm._variables->get("SysCall") == 0;
	}

	void logSpeechVars(uint32 clock) {
		static int last[6] = { 0, 0, 0, 0, 0, 0 };
		if (!getenv("DS2_VARLOG") || !g_engine)
			return;
		DarkSeed2::DarkSeed2Engine *e = static_cast<DarkSeed2::DarkSeed2Engine *>(g_engine);
		if (!e->_variables)
			return;
		for (int i = 0; i < 6; i++) {
			const int v = e->_variables->_variables.getValOrDefault(Common::String::format("SysTalking%d", i), 0);
			if (v != last[i])
				fprintf(stderr, "VARLOG %u SysTalking%d %d\n", clock, i, v);
			last[i] = v;
		}
	}

	// DS2_POINTERLOG: every change of whether the pointer is shown, with what may hide it
	void logPointer(uint32 clock) {
		static int last = -1;
		if (!getenv("DS2_POINTERLOG") || !g_engine)
			return;
		DarkSeed2::DarkSeed2Engine *e = static_cast<DarkSeed2::DarkSeed2Engine *>(g_engine);
		if (!e->_talkMan || !e->_graphics || !e->_movie || !e->_variables)
			return;
		DarkSeed2::ConversationBox &box = e->_graphics->getConversationBox();
		const int subtitle = e->_talkMan->hasSubtitle(), conv = box.isActive(), movie = e->_movie->isPlaying();
		const int speaking = conv && box._state != DarkSeed2::ConversationBox::kStateWaitUserAction;
		const int bar = e->_graphics->getInventoryBox().isVisible();
		const int state = CursorMan.isVisible() | (subtitle << 1) | (conv << 2) | (speaking << 3) | (bar << 4) | (movie << 5);
		if (state != last)
			fprintf(stderr, "POINTER %u shown=%d subtitle=%d conv=%d speaking=%d bar=%d movie=%d room=%s\n", clock, state & 1,
			        subtitle, conv, speaking, bar, movie, e->_graphics->getRoom().getName().c_str());
		last = state;
	}

	void step(uint32 clock) {
		logSpeechVars(clock);
		logPointer(clock);
		if (!loaded)
			load();
		if (clock == lastStep || !queue.empty())
			return;
		lastStep = clock;

		DarkSeed2::DarkSeed2Engine *vm = static_cast<DarkSeed2::DarkSeed2Engine *>(g_engine);
		if (clock > limit) {
			fprintf(stderr, "driver: time limit at script line %zu (%s)\n", next,
			        next < lines.size() ? lines[next].c_str() : "end");
			if (vm && vm->_events)
				dump(*vm, "timeout", clock);
			finish(3);
		}
		if (vm && vm->_talkMan)
			talking(*vm, clock);
		if (vm && vm->_mike && getenv("DS2_MIKELOG")) {
			// Every change of Mike's position, facing or walking picture
			static int32 lx = -1, ly = -1;
			static int ld = -1, lf = -1;
			const int d = (int)vm->_mike->_direction, f = vm->_mike->_walkFrame;
			if (vm->_mike->_x != lx || vm->_mike->_y != ly || d != ld || f != lf) {
				lx = vm->_mike->_x;
				ly = vm->_mike->_y;
				ld = d;
				lf = f;
				fprintf(stderr, "DRIVER mike %u %d %d %d %d\n", clock, (int)lx, (int)ly, ld, lf);
			}
		}
		if (filmLog && vm && vm->_graphics) {
			film(*vm, clock, "");
		}
		if (watchUntil && vm && vm->_graphics) {
			const ::Graphics::Surface &ws = vm->_graphics->_screen.getPaletted();
			uint64 h = 1469598103934665603ULL;
			for (int yy = watchRect[1]; yy < watchRect[3]; yy++)
				for (int xx = watchRect[0]; xx < watchRect[2]; xx++)
					h = (h ^ ((const byte *)ws.getBasePtr(xx, yy))[0]) * 1099511628211ULL;
			if (h != watchLast) {
				watchLast = h;
				watchLog += (watchLog.empty() ? "" : ", ") + std::string("[") + std::to_string(clock) + ", \"" + std::to_string(h % 1000000) + "\"]";
			}
			if (clock >= watchUntil) {
				watchUntil = 0;
				fprintf(out, "{\"label\": \"watch\", \"changes\": [%s]}\n", watchLog.c_str());
				fflush(out);
			}
		}
		if (clock < waitUntil || !vm || !vm->_events || vm->_events->_state == DarkSeed2::Events::kStateStarted)
			return;
		if (waitRoom) {
			if (vm->_graphics->getRoom().getName() == Common::String::format("%04d", waitRoom)) {
				waitRoom = 0;
			} else if (clock > waitRoomUntil) {
				fprintf(stderr, "DRIVER room %u not entered\n", waitRoom);
				waitRoom = 0;
			} else {
				return;
			}
		}
		if (next >= lines.size())
			finish(0);

		const std::string &line = lines[next];
		char cmd[32] = "", arg[512] = "";
		int a = 0, b = 0;
		sscanf(line.c_str(), "%31s %d %d", cmd, &a, &b);
		sscanf(line.c_str(), "%*s %511s", arg);
		const std::string c(cmd);

		if (c == "wait") {
			waitUntil = clock + a;
			next++;
		} else if (c == "click" || c == "rclick") {
			push(Common::EVENT_MOUSEMOVE, a, b);
			push(c == "click" ? Common::EVENT_LBUTTONDOWN : Common::EVENT_RBUTTONDOWN, a, b);
			push(c == "click" ? Common::EVENT_LBUTTONUP : Common::EVENT_RBUTTONUP, a, b);
			waitUntil = clock + 100;
			next++;
		} else if (c == "go" || c == "use" || c == "look") {
			// Step the cursor mode with the right button, as a player would, then click
			const int mode = c == "go" ? 0 : (c == "use" ? 1 : 2);
			const bool right = (int)vm->_events->_cursorMode != mode;
			push(Common::EVENT_MOUSEMOVE, a, b);
			push(right ? Common::EVENT_RBUTTONDOWN : Common::EVENT_LBUTTONDOWN, a, b);
			push(right ? Common::EVENT_RBUTTONUP : Common::EVENT_LBUTTONUP, a, b);
			waitUntil = clock + 100;
			if (!right)
				next++;
		} else if (c == "scaletest") {
			// Scale a synthetic picture as the engine does and print it: "W H SCALE MIRRORED" (the scale in 128ths).
			// Pixel x of the file row r (the first row in the file is the bottom one) holds 1 + (x + 7 r) % 250.
			int sw = 0, sh = 0, sc = 0, mirrored = 0, wordA = 11, wordB = 17;
			sscanf(line.c_str(), "%*s %d %d %d %d %d %d", &sw, &sh, &sc, &mirrored, &wordA, &wordB);

			DarkSeed2::Sprite src;
			src.create(sw, sh);
			byte *px = (byte *)src.getPaletted().getPixels();
			for (int r = 0; r < sh; r++)
				for (int xx = 0; xx < sw; xx++)
					px[(sh - 1 - r) * src.getPaletted().pitch + xx] = 1 + (xx + 7 * r) % 250;
			// The placement words (default 11, 17): the top left corner lies that far from the feet
			src._feetX = -wordA;
			src._feetY = -wordB;
			if (mirrored)
				src.flipHorizontally();
			src.setScale(sc * (FRAC_ONE / 128));

			const int dw = src.getWidth(), dh = src.getHeight();
			DarkSeed2::Sprite dst;
			dst.create(dw, dh);
			dst.blit(src, 0, 0, false);

			fprintf(out, "{\"label\": \"scaletest\", \"size\": [%d, %d], \"rows\": [", dw, dh);
			for (int r = 0; r < dh; r++) {
				fprintf(out, "%s[", r ? ", " : "");
				for (int xx = 0; xx < dw; xx++)
					fprintf(out, "%s%d", xx ? ", " : "", ((const byte *)dst.getPaletted().getPixels())[(dh - 1 - r) * dst.getPaletted().pitch + xx]);
				fputs("]", out);
			}
			fprintf(out, "], \"feet\": [%d, %d]}\n", (int)src.getFeetX(), (int)src.getFeetY());
			fflush(out);
			next++;
		} else if (c == "set") {
			// "NAME VALUE": set a game variable
			char vname[64];
			int vvalue = 0;
			if (sscanf(line.c_str(), "%*s %63s %d", vname, &vvalue) >= 1)
				vm->_variables->set(vname, vvalue);
			next++;
		} else if (c == "watch") {
			// "x0 y0 x1 y1 MS": record when the picture in the rectangle changes during the next MS milliseconds
			int ms = 0;
			sscanf(line.c_str(), "%*s %d %d %d %d %d", &watchRect[0], &watchRect[1], &watchRect[2], &watchRect[3], &ms);
			watchLog.clear();
			watchLast = 0;
			watchUntil = clock + ms;
			waitUntil = clock + ms + 100;
			next++;
		} else if (c == "bmpcheck") {
			// Load a BMP of the game folder as a sprite and print its size and a sum of its pixels (top row first)
			Common::File bf;
			DarkSeed2::Sprite sp;
			if (bf.open(Common::Path(arg)) && sp.loadFromBMP(bf)) {
				const Graphics::Surface &su = sp.getPaletted();
				uint32 sum = 0, first = 0;
				for (int y = 0; y < su.h; y++)
					for (int x = 0; x < su.w; x++) {
						const byte v = *((const byte *)su.getBasePtr(x, y));
						sum += v * (1 + (x + 3 * y) % 251);
						if (y == 0 && x < 8)
							first = first * 31 + v;
					}
				fprintf(stderr, "BMPCHECK %s %d %d sum %u first %u\n", arg, su.w, su.h, sum, first);
			} else {
				fprintf(stderr, "BMPCHECK %s failed\n", arg);
			}
			next++;
		} else if (c == "fx") {
			// Play one effect four times and print which of the four are still playing
			int ids[4] = { -1, -1, -1, -1 };
			for (int i = 0; i < 4; i++)
				vm->_sound->playEffect(*vm->_resources, arg, &ids[i]);
			fprintf(stderr, "FX %s playing %d %d %d %d\n", arg, (int)vm->_sound->isIDPlaying(ids[0]), (int)vm->_sound->isIDPlaying(ids[1]),
			        (int)vm->_sound->isIDPlaying(ids[2]), (int)vm->_sound->isIDPlaying(ids[3]));
			next++;
		} else if (c == "say") {
			// "A B C": ask for three lines at once, the variable SysTalking5 following the second
			char a1[32] = "", a2[32] = "", a3[32] = "";
			sscanf(line.c_str(), "%*s %31s %31s %31s", a1, a2, a3);
			vm->_talkMan->talk(*vm->_resources, a1);
			vm->_talkMan->talk(*vm->_resources, a2);
			vm->_talkMan->setSpeechVar("SysTalking5");
			vm->_talkMan->talk(*vm->_resources, a3);
			fprintf(stderr, "SAID\n");
			next++;
		} else if (c == "convtest") {
			// "NAME SEED": hold the conversation NAME on its own (not shown), picking an entry by a small random sequence from SEED
			// (entry number = random number modulo the number of listed entries) until it ends or 40 picks were made. Prints, for each
			// step, the texts of the listed entries and the number picked.
			char cname[64] = "";
			unsigned int seed = 1;
			sscanf(line.c_str(), "%*s %63s %u", cname, &seed);
			// One conversation object for all of them, as the game has: what it remembers between talks is what is tested
			static DarkSeed2::Conversation *convp = 0;
			if (!convp)
				convp = new DarkSeed2::Conversation(*vm->_variables);
			DarkSeed2::Conversation &conv = *convp;
			fprintf(out, "{\"label\": \"convtest\", \"name\": \"%s\", \"ok\": %d, \"steps\": [", cname, conv.parse(*vm->_resources, cname) ? 1 : 0);
			for (int step = 0; step < 40; step++) {
				Common::Array<DarkSeed2::TalkLine *> lines = conv.getCurrentLines(*vm->_resources);
				if (lines.empty())
					break;
				std::vector<Common::String> names;
				fprintf(out, "%s{\"list\": [", step ? ", " : "");
				for (uint li = 0; li < lines.size(); li++) {
					const byte *tp = lines[li]->hasTXT() ? lines[li]->getTXT().getText() : (const byte *)lines[li]->getResourceName().c_str();
					names.push_back(lines[li]->getName());
					fprintf(out, "%s\"", li ? ", " : "");
					for (; tp && *tp; tp++) {
						if ((*tp < 0x20) || (*tp >= 0x7F) || (*tp == '"') || (*tp == '\\'))
							fprintf(out, "\\u%04x", (unsigned)*tp);
						else
							fputc(*tp, out);
					}
					fputc('"', out);
				}
				seed = seed * 1103515245u + 12345u;
				const uint pick = ((seed >> 16) & 0x7FFF) % lines.size();
				fprintf(out, "], \"pick\": %u}", pick);
				conv.discardLines(lines);
				conv.pick(names[pick]);
			}
			fputs("]}\n", out);
			fflush(out);
			next++;
		} else if (c == "vartest") {
			// "HEXTEXT VALUE": a condition or change text (hex, so it can hold spaces) on a table of 25 variables, the first
			// being "!Dummy" and the ones from 21 on ALPHA, BETA, GAMMA and ZETA: the 25 variables start at 0 except ALPHA
			// (VALUE), BETA (VALUE + 22), GAMMA (VALUE + 23) and ZETA (VALUE + 24); prints the condition's result and the values after the change
			char hex[1024] = "";
			int base = 0;
			sscanf(line.c_str(), "%*s %1023s %d", hex, &base);
			Common::String text;
			for (size_t hi = 0; hex[hi] && hex[hi + 1]; hi += 2) {
				unsigned int ch = 0;
				sscanf(hex + hi, "%2x", &ch);
				text += (char)ch;
			}
			static const char *kNames[25] = { "!Dummy", "AAAAAAAAAAA01", "AAAAAAAAAAA02", "AAAAAAAAAAA03", "AAAAAAAAAAA04", "AAAAAAAAAAA05",
				"AAAAAAAAAAA06", "AAAAAAAAAAA07", "AAAAAAAAAAA08", "AAAAAAAAAAA09", "AAAAAAAAAAA10", "AAAAAAAAAAA11", "AAAAAAAAAAA12",
				"AAAAAAAAAAA13", "AAAAAAAAAAA14", "AAAAAAAAAAA15", "AAAAAAAAAAA16", "AAAAAAAAAAA17", "AAAAAAAAAAA18", "AAAAAAAAAAA19",
				"AAAAAAAAAAA20", "ALPHA", "BETA", "GAMMA", "ZETA" };
			bool cond = false;
			int after[25];
			const DarkSeed2::Variables::VarMap savedVars = vm->_variables->_variables;
			const DarkSeed2::Variables::VarMap savedLocal = vm->_variables->_localVariables;
			for (int pass = 0; pass < 2; pass++) {
				vm->_variables->_variables.clear();
				vm->_variables->_localVariables.clear();
				for (int vi = 0; vi < 25; vi++) {
					int v = (vi >= 21) ? ((vi == 21) ? base : base + vi) : 0;
					vm->_variables->_variables.setVal(kNames[vi], (int16)(v & 0xFFFF));
				}
				if (pass == 0) {
					cond = vm->_variables->evalTermText(text);
				} else {
					vm->_variables->evalChange(text);
					for (int vi = 0; vi < 25; vi++)
						after[vi] = (uint16)vm->_variables->_variables.getVal(kNames[vi]);
				}
			}
			vm->_variables->_variables = savedVars;
			vm->_variables->_localVariables = savedLocal;
			fprintf(out, "{\"label\": \"vartest\", \"cond\": %d, \"after\": [", cond ? 1 : 0);
			for (int vi = 0; vi < 25; vi++)
				fprintf(out, "%s%d", vi ? ", " : "", after[vi]);
			fputs("]}\n", out);
			fflush(out);
			next++;
		} else if (c == "path") {
			// The path search of the player: "SX SY GX GY BLOCK" (BLOCK: the value of SysMapBlock); prints the corner points
			int sx = 0, sy = 0, gx = 0, gy = 0, block = 0;
			sscanf(line.c_str(), "%*s %d %d %d %d %d", &sx, &sy, &gx, &gy, &block);
			vm->_mike->_pathfinder->setBlockValue(block);
			Common::List<DarkSeed2::Position> wp = vm->_mike->_pathfinder->findPath(sx, sy, gx, gy);
			fprintf(out, "{\"label\": \"path\", \"args\": [%d, %d, %d, %d, %d], \"points\": [", sx, sy, gx, gy, block);
			bool firstp = true;
			for (Common::List<DarkSeed2::Position>::iterator pit = wp.begin(); pit != wp.end(); ++pit) {
				fprintf(out, "%s[%d, %d]", firstp ? "" : ", ", (int)pit->x, (int)pit->y);
				firstp = false;
			}
			fputs("]}\n", out);
			fflush(out);
			next++;
		} else if (c == "walkmap") {
			// The path finder's grid of the current room, one hex byte per cell
			DarkSeed2::Pathfinder &pf = *vm->_mike->_pathfinder;
			fprintf(out, "{\"label\": \"walkmap\", \"room\": \"%s\", \"top\": %d, \"height\": %d, \"cells\": \"",
			        vm->_graphics->getRoom().getName().c_str(), (int)pf._topY, (int)pf._cellHeight);
			for (int i = 0; i < DarkSeed2::Pathfinder::kColumns * DarkSeed2::Pathfinder::kRows; i++)
				fprintf(out, "%02x", pf._cells[i]);
			fputs("\"}\n", out);
			fflush(out);
			next++;
		} else if (c == "newgame") {
			// The new game of the F6 key, without its question
			vm->_events->_newGame = true;
			next++;
		} else if (c == "mikescale") {
			fprintf(stderr, "MIKESCALE pos %d %d scale %d factors %d %d %d state %d dir %d\n", vm->_mike->_x, vm->_mike->_y,
			        (int)vm->_mike->_scale, vm->_mike->_scaleFactors[0], vm->_mike->_scaleFactors[1], vm->_mike->_scaleFactors[2],
			        (int)vm->_mike->_animState, (int)vm->_mike->_direction);
			next++;
		} else if (c == "spritescan") {
			// List every BMP resource with its placement words and size
			std::vector<Common::String> names;
			for (DarkSeed2::ResourceMap::iterator rit = vm->_resources->_resources.begin(); rit != vm->_resources->_resources.end(); ++rit) {
				if (rit->_key.hasSuffixIgnoreCase(".BMP"))
					names.push_back(rit->_key);
			}
			for (size_t ni = 0; ni < names.size(); ni++) {
				Common::SeekableReadStream *rs = vm->_resources->getResource(names[ni]);
				if (!rs)
					continue;
				byte hdr[0x30];
				if (rs->read(hdr, sizeof(hdr)) == sizeof(hdr) && hdr[0] == 'B' && hdr[1] == 'M') {
					int32 w = (int32)READ_LE_UINT32(hdr + 18), h = (int32)READ_LE_UINT32(hdr + 22);
					int a = (int16)READ_LE_UINT16(hdr + 0x26), b = (int16)READ_LE_UINT16(hdr + 0x28);
					int cc = (int16)READ_LE_UINT16(hdr + 0x2a), d = (int16)READ_LE_UINT16(hdr + 0x2c);
					fprintf(stderr, "SPRITE %s %d %d %d %d %d %d\n", names[ni].c_str(), w, h, a, b, cc, d);
				}
				delete rs;
			}
			next++;
		} else if (c == "res") {
			// Write a game resource to the folder named by DS2_RESDIR
			Common::String rname(arg);
			if (const char *dir = getenv("DS2_RESDIR")) {
				if (vm->_resources->hasResource(rname)) {
					Common::SeekableReadStream *rs = vm->_resources->getResource(rname);
					std::string path = std::string(dir) + "/" + rname.c_str();
					FILE *rf = fopen(path.c_str(), "wb");
					byte rbuf[4096];
					uint32 rn;
					while (rf && (rn = rs->read(rbuf, sizeof(rbuf))) > 0)
						fwrite(rbuf, 1, rn, rf);
					if (rf)
						fclose(rf);
					delete rs;
				}
			}
			next++;
		} else if (c == "room") {
			// Change room as the console command does; b is the room we pretend to come from (0: the previous one).
			// The engine only changes room when nothing runs: end what the last room started
			vm->_graphics->getConversationBox().stop();
			vm->_talkMan->endTalk();
			vm->_inter->clear();
			vm->_variables->set("SysCall", 0);
			vm->_variables->set("SysCutScene", 0);
			vm->_events->setNextRoom(a);
			if (b)
				vm->_events->_lastRoom = Common::String::format("%04d", b);
			// The change happens when the engine is free (not while it speaks): wait until it did
			waitUntil = clock + 3000;
			waitRoom = a;
			waitRoomUntil = clock + 240000;
			next++;
		} else if (c == "save") {
			Common::Error e = vm->saveGameState(a, "harness");
			fprintf(stderr, "DRIVER save %d (%d)\n", a, (int)e.getCode());
			next++;
		} else if (c == "load") {
			// Load a save slot of the running game
			Common::Error e = vm->loadGameState(a);
			fprintf(stderr, "DRIVER load %d (%d) %s\n", a, (int)e.getCode(), e.getDesc().c_str());
			next++;
		} else if (c == "title") {
			// The title menu takes clicks once its videos are over
			const DarkSeed2::Events::State state = vm->_events->_state;
			if (state < DarkSeed2::Events::kStateIntro1 || state > DarkSeed2::Events::kStateIntro3 ||
			    vm->_movie->isPlaying())
				idleSince = 0;
			else if (!idleSince)
				idleSince = clock;
			else if (clock - idleSince >= 1000) {
				idleSince = 0;
				next++;
			}
		} else if (c == "still") {
			const uint32 h = screenHash(*vm);
			if (!stillStart)
				stillStart = clock;
			if (h != stillHash || !stillSince) {
				stillHash = h;
				stillSince = clock;
			}
			if (clock - stillSince >= 2000 || clock - stillStart >= 30000) {
				stillSince = stillStart = 0;
				next++;
			}
		} else if (c == "subtitle") {
			// Wait until a subtitle has just come up
			if (vm->_talkMan->hasSubtitle())
				next++;
		} else if (c == "idle") {
			if (!idle(*vm))
				idleSince = 0;
			else if (!idleSince)
				idleSince = clock;
			else if (clock - idleSince >= 3000) {
				idleSince = 0;
				next++;
			}
		} else if (c == "box") {
			// Wait for the conversation box to offer its lines
			DarkSeed2::ConversationBox &box = vm->_graphics->getConversationBox();
			if (!box.isActive() || box._state != DarkSeed2::ConversationBox::kStateWaitUserAction || box._lines.empty())
				idleSince = 0;
			else if (!idleSince)
				idleSince = clock;
			else if (clock - idleSince >= 500) {
				idleSince = 0;
				next++;
			}
		} else if (c == "choose") {
			DarkSeed2::ConversationBox &box = vm->_graphics->getConversationBox();
			if (!box.isActive() || box._state != DarkSeed2::ConversationBox::kStateWaitUserAction || box._lines.empty()) {
				idleSince = 0;
				return;
			}
			if (!idleSince)
				idleSince = clock;
			if (clock - idleSince < 1000)
				return;
			idleSince = 0;
			fputs("{\"choices\": [", out);
			for (uint i = 0; i < box._lines.size(); i++)
				fprintf(out, "%s\"%s\"", i ? ", " : "", escape(box._lines[i]->getName()).c_str());
			fprintf(out, "], \"picked\": %d}\n", a);
			fprintf(stderr, "DRIVER choice %u %d\n", clock, a);
			if (filmLog)
				film(*vm, clock, "choice");
			fflush(out);
			if (a >= (int)box._lines.size()) {
				fprintf(stderr, "driver: no choice %d\n", a);
				finish(4);
			}
			pickedLine = box._lines[a]->talk;
			static_cast<DarkSeed2::ConversationBoxWindows &>(box).pickLine(box._lines[a]);
			next++;
		} else if (c == "items") {
			// Every inventory item with the conditions of its first look
			const Common::Array<DarkSeed2::Inventory::Item> &items = vm->_graphics->getInventoryBox()._inventory->_items;
			for (uint i = 0; i < items.size(); i++) {
				std::string conds;
				if (!items[i].looks.empty())
					for (Common::List<Common::String>::const_iterator it = items[i].looks[0].conditions.begin(); it != items[i].looks[0].conditions.end(); ++it)
						conds += std::string("[") + it->c_str() + "] ";
				fprintf(stderr, "ITEM %s %s\n", items[i].name.c_str(), conds.c_str());
			}
			next++;
		} else if (c == "bar") {
			// The inventory bar: whether it is up, the first item shown and the items the player has, left to right
			DarkSeed2::InventoryBox &box = vm->_graphics->getInventoryBox();
			std::string names;
			for (uint i = 0; i < box._visibleItems.size(); i++)
				names += std::string(" ") + box._visibleItems[i]->curLook->spriteName.c_str();
			fprintf(stderr, "BAR visible=%d first=%u count=%u%s\n", (int)box.isVisible(), (uint)box._firstItem,
			        (uint)box._visibleItems.size(), names.c_str());
			next++;
		} else if (c == "cursors") {
			// Every cursor the engine would give to the backend: name, size, key colour and which pixels are the key colour
			// (one text row per picture line, '.' for the key colour, '#' for anything else)
			for (DarkSeed2::Cursors::CursorMap::iterator it = vm->_cursors->_cursors.begin(); it != vm->_cursors->_cursors.end(); ++it) {
				const DarkSeed2::Cursors::Cursor &cur = it->_value;
				const byte *px = (const byte *)cur.sprite->getPaletted().getPixels();
				std::string rows;
				for (int y = 0; y < cur.height; y++) {
					for (int x = 0; x < cur.width; x++)
						rows += (px[y * cur.width + x] == cur.keyColor) ? '.' : '#';
					rows += '/';
				}
				fprintf(out, "{\"cursor\": \"%s\", \"w\": %d, \"h\": %d, \"key\": %d, \"rows\": \"%s\"}\n",
				        escape(it->_key).c_str(), (int)cur.width, (int)cur.height, (int)cur.keyColor, rows.c_str());
			}
			fflush(out);
			next++;
		} else if (c == "configs") {
			// The room's sprite configs: animation, conditions, running, and the first frames
			for (Common::List<DarkSeed2::RoomConfig *>::iterator it = vm->_roomConfMan->_configs.begin();
			     it != vm->_roomConfMan->_configs.end(); ++it) {
				DarkSeed2::RoomConfig *rc = *it;
				std::string conds;
				for (Common::List<Common::String>::iterator c2 = rc->_conditions.begin(); c2 != rc->_conditions.end(); ++c2)
					conds += std::string("[") + c2->c_str() + "] ";
				std::string extra;
				if (rc->getType() == DarkSeed2::RoomConfig::kTypeMusic)
					extra = std::string(" midi=") + static_cast<DarkSeed2::RoomConfigMusic *>(rc)->_midi.c_str();
				if (rc->getType() == DarkSeed2::RoomConfig::kTypeSprite) {
					DarkSeed2::RoomConfigSprite *sp = static_cast<DarkSeed2::RoomConfigSprite *>(rc);
					extra = std::string(" anim=") + sp->_anim.c_str() + " loop=" + sp->_loopCond.c_str() +
					        " status0=" + std::to_string(sp->_status[0]) + " frames=" + std::to_string(sp->_frames.size()) + " idx=" + std::to_string(sp->_spriteIDX) +
					        " pos=" + std::to_string(sp->_curPos) + " count=" + std::to_string(sp->_counter);
					extra += " seq=";
					for (uint k = 0; k < sp->_frames.size(); k++)
						extra += std::to_string(sp->_frames[k].frame) + "@" + std::to_string(sp->_frames[k].x) + "," + std::to_string(sp->_frames[k].y) + " ";
					extra += "loop=" + std::to_string(sp->_loopStart) + ".." + std::to_string(sp->_loopEnd) + " st=" + std::to_string(sp->_status[1]) + "," + std::to_string(sp->_status[2]) + "," + std::to_string(sp->_status[3]) + "," + std::to_string(sp->_status[4]) + "," + std::to_string(sp->_status[5]);
				}
				// "used": the answer the config acts on; "met": what its conditions say right now
				fprintf(out, "{\"label\": \"%s\", \"config\": \"type %d running %d used %d met %d cond %s%s\"}\n", arg, (int)rc->getType(),
				        (int)rc->isRunning(), (int)rc->_conditionsState, (int)vm->_variables->evalCondition(rc->_conditions), escape(conds.c_str()).c_str(), escape(extra.c_str()).c_str());
			}
			fflush(out);
			next++;
		} else if (c == "objects") {
			// Hotspots with something to do right now: name, area, verbs
			DarkSeed2::Room &room = vm->_graphics->getRoom();
			fprintf(stderr, "ROOM %s mike %d %d\n", room.getName().c_str(), (int)vm->_mike->_x, (int)vm->_mike->_y);
			Common::Array<DarkSeed2::Object> &objs = room.getObjects();
			for (uint i = 0; i < objs.size(); i++) {
				DarkSeed2::Object &o = objs[i];
				std::string verbs;
				if (o.hasActiveVerb(DarkSeed2::kObjectVerbGo)) verbs += "G";
				if (o.hasActiveVerb(DarkSeed2::kObjectVerbLook)) verbs += "L";
				if (o.hasActiveVerb(DarkSeed2::kObjectVerbUse)) verbs += "U";
				if (!verbs.empty())
					fprintf(stderr, "OBJ %s %d %d %d %d %s\n", o.getName().c_str(), (int)o._area.left, (int)o._area.top,
					        (int)o._area.right, (int)o._area.bottom, verbs.c_str());
			}
			next++;
		} else if (c == "auto") {
			// Wait until nothing happens; answer conversations: a line not yet picked, else the last one
			DarkSeed2::ConversationBox &box = vm->_graphics->getConversationBox();
			if (box.isActive() && box._state == DarkSeed2::ConversationBox::kStateWaitUserAction && !box._lines.empty()) {
				if (!idleSince) idleSince = clock;
				else if (clock - idleSince >= 1000) {
					idleSince = 0;
					uint pick = box._lines.size() - 1;
					for (uint i = 0; i < box._lines.size(); i++)
						if (!picked.count(box._lines[i]->getName().c_str())) { pick = i; break; }
					bool done = false;
					for (uint k = 0; k < preferred.size() && !done; k++)
						for (uint i = 0; i < box._lines.size(); i++)
							if (preferred[k] == box._lines[i]->getName().c_str()) {
								pick = i; done = true; preferred.erase(preferred.begin() + k); break;
							}
					fprintf(stderr, "DRIVER pick %s of", box._lines[pick]->getName().c_str());
					for (uint i = 0; i < box._lines.size(); i++)
						fprintf(stderr, " %s", box._lines[i]->getName().c_str());
					fputc('\n', stderr);
					if (++talkCount > 150) { fprintf(stderr, "driver: conversation does not end\n"); finish(5); }
					picked.insert(box._lines[pick]->getName().c_str());
					static_cast<DarkSeed2::ConversationBoxWindows &>(box).pickLine(box._lines[pick]);
				}
			} else if (!idle(*vm) || vm->_variables->get("LastAction") != 4)
				idleSince = 0;
			else if (!idleSince)
				idleSince = clock;
			else if (clock - idleSince >= 3000) {
				idleSince = 0;
				talkCount = 0;
				next++;
			}
		} else if (c == "prefer") {
			// Lines to pick first, by name, the next times they are offered
			preferred.push_back(arg);
			next++;
		} else if (c == "act") {
			// act go|look|use NAME: click the named hotspot
			char verb[16] = "";
			int off = 0;
			sscanf(line.c_str(), "%*s %15s %n", verb, &off);
			const Common::String name(line.c_str() + off);
			const int mode = !strcmp(verb, "go") ? 0 : (!strcmp(verb, "use") ? 1 : 2);
			DarkSeed2::Object *o = vm->_graphics->getRoom().findObject(name);
			if (!o) {
				fprintf(stderr, "driver: no object '%s' in room %s\n", name.c_str(), vm->_graphics->getRoom().getName().c_str());
				finish(6);
			}
			int x = (o->_area.left + o->_area.right) / 2, y = (o->_area.top + o->_area.bottom) / 2;
			// If another object lies over the middle, take the nearest point where this one is on top
			if (vm->_graphics->getRoom().findObject((uint32)x, (uint32)y) != o) {
				int best = -1, bx = x, by = y;
				for (int py = o->_area.top; py < o->_area.bottom; py += 4)
					for (int px = o->_area.left; px < o->_area.right; px += 4) {
						const int d = (px - x) * (px - x) + (py - y) * (py - y);
						if (vm->_graphics->getRoom().findObject((uint32)px, (uint32)py) == o && (best < 0 || d < best)) {
							best = d; bx = px; by = py;
						}
					}
				x = bx; y = by;
			}
			const bool right = (int)vm->_events->_cursorMode != mode;
			push(Common::EVENT_MOUSEMOVE, x, y);
			push(right ? Common::EVENT_RBUTTONDOWN : Common::EVENT_LBUTTONDOWN, x, y);
			push(right ? Common::EVENT_RBUTTONUP : Common::EVENT_LBUTTONUP, x, y);
			waitUntil = clock + 100;
			if (!right) {
				fprintf(stderr, "DRIVER act %u %s %s\n", clock, verb, name.c_str());
				next++;
			}
		} else if (c == "hold") {
			// hold NAME [SHOT]: open the bar, scroll to the item and click it, as a player would
			char name[64] = "", shotPath[512] = "";
			sscanf(line.c_str(), "%*s %63s %511s", name, shotPath);
			DarkSeed2::InventoryBox &ib = vm->_graphics->getInventoryBox();
			const int top = 480 - (int)ib.getHeight();
			if (++barSteps > 60) {
				fprintf(stderr, "driver: cannot hold '%s' (bar %d, first %u)\n", name, (int)ib.isVisible(), (uint)ib._firstItem);
				finish(7);
			}
			waitUntil = clock + 200;
			if (barClicked) {
				if (!vm->_events->_itemMode || !vm->_events->_itemRef || !vm->_events->_itemRef->name.equalsIgnoreCase(name)) {
					fprintf(stderr, "driver: the click did not take '%s'\n", name);
					finish(7);
				}
				// Moving well above the bar closes it
				push(Common::EVENT_MOUSEMOVE, 320, 200);
				barClicked = false;
				barSteps = 0;
				next++;
			} else if (!ib.isVisible()) {
				push(Common::EVENT_MOUSEMOVE, 320, 300);
				push(Common::EVENT_MOUSEMOVE, 320, 475);
			} else {
				int index = -1;
				for (uint i = 0; i < ib._visibleItems.size(); i++)
					if (ib._visibleItems[i]->name.equalsIgnoreCase(name))
						index = i;
				if (index < 0) {
					fprintf(stderr, "driver: '%s' is not in the bar\n", name);
					finish(7);
				}
				const int slot = index - (int)ib._firstItem;
				if (slot < 0 || slot >= 10) {
					const int x = slot < 0 ? 40 : 600;
					push(Common::EVENT_MOUSEMOVE, x, top + 35);
					push(Common::EVENT_LBUTTONDOWN, x, top + 35);
					push(Common::EVENT_LBUTTONUP, x, top + 35);
					fprintf(stderr, "DRIVER scroll %s\n", slot < 0 ? "left" : "right");
				} else {
					// The arrows cover the outer part of the first and last slots
					const int x = 95 + 50 * slot;
					const bool right = (int)vm->_events->_cursorMode != 1;
					push(Common::EVENT_MOUSEMOVE, x, top + 35);
					if (!right && shotPath[0] && !barShot) {
						// Let the bar be drawn before taking its picture
						barShot = true;
						return;
					}
					if (!right && shotPath[0])
						shot(*vm, shotPath);
					push(right ? Common::EVENT_RBUTTONDOWN : Common::EVENT_LBUTTONDOWN, x, top + 35);
					push(right ? Common::EVENT_RBUTTONUP : Common::EVENT_LBUTTONUP, x, top + 35);
					if (!right) {
						fprintf(stderr, "DRIVER bar %s item %d of %u, slot %d\n", name, index + 1,
						        (uint)ib._visibleItems.size(), slot);
						barClicked = true;
						barShot = false;
					}
				}
			}
		} else if (c == "drop") {
			// Put the held item away with a use click on nothing
			if (!vm->_events->_itemMode) {
				next++;
			} else {
				int x = -1, y = -1;
				for (int py = 20; py < 360 && x < 0; py += 10)
					for (int px = 10; px < 630; px += 10)
						if (!vm->_graphics->getRoom().findObject((uint32)px, (uint32)py)) {
							x = px; y = py;
							break;
						}
				if (x < 0 || ++barSteps > 60) {
					fprintf(stderr, "driver: cannot put the item away\n");
					finish(7);
				}
				const bool right = (int)vm->_events->_cursorMode != 1;
				push(Common::EVENT_MOUSEMOVE, x, y);
				push(right ? Common::EVENT_RBUTTONDOWN : Common::EVENT_LBUTTONDOWN, x, y);
				push(right ? Common::EVENT_RBUTTONUP : Common::EVENT_LBUTTONUP, x, y);
				waitUntil = clock + 200;
				if (!right) {
					fprintf(stderr, "DRIVER drop at %d %d\n", x, y);
					barSteps = 0;
					next++;
				}
			}
		} else if (c == "inv") {
			const DarkSeed2::InventoryBox &ib = vm->_graphics->getInventoryBox();
			fprintf(stderr, "INV");
			for (uint i = 0; i < ib._visibleItems.size(); i++)
				fprintf(stderr, " [%s]", ib._visibleItems[i]->name.c_str());
			fputc('\n', stderr);
			next++;
		} else if (c == "dump") {
			dump(*vm, arg, clock);
			next++;
		} else if (c == "move") {
			push(Common::EVENT_MOUSEMOVE, a, b);
			waitUntil = clock + 500;
			next++;
		} else if (c == "shot") {
			shot(*vm, arg);
			next++;
		} else if (c == "wrap") {
			// wrap WIDTH IN OUT: break every line of a file as the engine does. OUT gets a first line with the font height,
			// then per input line its rows separated by tabs
			int width = 0;
			char in[512], res[512];
			sscanf(line.c_str(), "%*s %d %511s %511s", &width, in, res);
			FILE *src = fopen(in, "rb");
			FILE *dst = fopen(res, "wb");
			fprintf(dst, "%d\n", (int)vm->_fontMan->getFontHeight());
			char text[4096];
			while (fgets(text, sizeof(text), src)) {
				text[strcspn(text, "\n")] = 0;
				if (!text[0])
					continue;
				DarkSeed2::FontManager::TextList rows;
				vm->_fontMan->wordWrapText(DarkSeed2::TextLine(Common::String(text)), width, rows);
				for (uint32 i = 0; i < rows.size(); i++)
					fprintf(dst, "%s%s", i ? "\t" : "", (const char *)rows[i].getText());
				fputc('\n', dst);
			}
			fclose(src);
			fclose(dst);
			next++;
		} else if (c == "screen") {
			// Like shot, but while a video shows its own colours, with those
			const ::Graphics::Surface &s = vm->_graphics->_screen.getPaletted();
			const byte *colors = vm->_graphics->_hasMoviePalette ? vm->_movie->_videoPalette : vm->_graphics->getScreenPalette().get();
			FILE *f = fopen(arg, "wb");
			fprintf(f, "%d %d\n", s.w, s.h);
			fwrite(colors, 1, 768, f);
			fwrite(s.getPixels(), 1, s.w * s.h, f);
			fclose(f);
			next++;
		} else if (c == "overlay") {
			// The dialog on top, if any, as a picture: size line, then 16-bit 5-6-5 pixels
			FILE *f = fopen(arg, "wb");
			const bool visible = g_overlay->isOverlayVisible() && !g_overlay->pixels.empty();
			fprintf(f, "%d %d\n", visible ? g_overlay->getOverlayWidth() : 0, visible ? g_overlay->getOverlayHeight() : 0);
			if (visible)
				fwrite(&g_overlay->pixels[0], 2, g_overlay->pixels.size(), f);
			fclose(f);
			fprintf(stderr, "OVERLAY %s visible %d\n", arg, (int)visible);
			next++;
		} else if (c == "key") {
			// One character, or the name of a key (SPACE, RETURN, LEFT, RIGHT, UP, DOWN, F6, F7, F8, F9, F11, ESCAPE), pressed and let go
			Common::KeyState ks((Common::KeyCode)arg[0], arg[0]);
			const Common::String name(arg);
			if (name == "SPACE")       ks = Common::KeyState(Common::KEYCODE_SPACE, ' ');
			else if (name == "RETURN") ks = Common::KeyState(Common::KEYCODE_RETURN, '\r');
			else if (name == "LEFT")   ks = Common::KeyState(Common::KEYCODE_LEFT, 0);
			else if (name == "RIGHT")  ks = Common::KeyState(Common::KEYCODE_RIGHT, 0);
			else if (name == "UP")     ks = Common::KeyState(Common::KEYCODE_UP, 0);
			else if (name == "DOWN")   ks = Common::KeyState(Common::KEYCODE_DOWN, 0);
			else if (name == "F6")     ks = Common::KeyState(Common::KEYCODE_F6, 0);
			else if (name == "F7")     ks = Common::KeyState(Common::KEYCODE_F7, 0);
			else if (name == "F8")     ks = Common::KeyState(Common::KEYCODE_F8, 0);
			else if (name == "F9")     ks = Common::KeyState(Common::KEYCODE_F9, 0);
			else if (name == "F11")    ks = Common::KeyState(Common::KEYCODE_F11, 0);
			else if (name == "ESCAPE") ks = Common::KeyState(Common::KEYCODE_ESCAPE, 27);
			Common::Event e;
			e.type = Common::EVENT_KEYDOWN;
			e.kbd = ks;
			queue.push_back(e);
			e.type = Common::EVENT_KEYUP;
			queue.push_back(e);
			waitUntil = clock + 500;
			next++;
		} else if (c == "probe") {
			// What the keys act on: the video, the conversation list and the line being spoken
			DarkSeed2::ConversationBox &box = vm->_graphics->getConversationBox();
			fprintf(stderr, "PROBE %u movie %d %s box %d state %d selected %u talk %d subtitle %d steps %u cursor %d cansave %d inv %d\n", clock,
			        (int)vm->_movie->isPlaying(), vm->_movie->_fileName.c_str(), (int)box.isActive(), (int)box._state, box._selected, vm->_talkMan->_curTalk,
			        (int)vm->_talkMan->hasSubtitle(), vm->_talkMan->getLineSteps(), (int)vm->_events->_cursorMode,
			        (int)vm->_events->canSave(), (int)vm->_graphics->getInventoryBox().isVisible());
			next++;
		} else if (c == "quit") {
			finish(0);
		} else {
			fprintf(stderr, "driver: unknown command %s\n", line.c_str());
			finish(2);
		}
	}
};

Script g_script;

} // End of anonymous namespace

/*
 * Include header files needed for the getFilesystemFactory() method.
 */
#if defined(__amigaos4__)
	#include "backends/fs/amigaos/amigaos-fs-factory.h"
#elif defined(__MORPHOS__)
	#include "backends/fs/morphos/morphos-fs-factory.h"
#elif defined(POSIX)
	#include "backends/fs/posix/posix-fs-factory.h"
#elif defined(RISCOS)
	#include "backends/fs/riscos/riscos-fs-factory.h"
#elif defined(WIN32)
	#include "backends/fs/windows/windows-fs-factory.h"
#endif

class OSystem_NULL : public ModularMixerBackend, public ModularGraphicsBackend, Common::EventSource {
public:
	OSystem_NULL(bool silenceLogs);
	virtual ~OSystem_NULL();

	virtual void initBackend();
	// Like the SDL and OpenGL backends, so that cursor decoders keep their transparency in a mask
	virtual bool hasFeature(Feature f) { return f == kFeatureCursorMask || ModularGraphicsBackend::hasFeature(f); }

	virtual bool pollEvent(Common::Event &event);

	virtual Common::MutexInternal *createMutex();
	virtual uint32 getMillis(bool skipRecord = false);
	virtual void delayMillis(uint msecs);
	virtual void getTimeAndDate(TimeDate &td, bool skipRecord = false) const;

	virtual void quit();

	virtual void logMessage(LogMessageType::Type type, const char *message);

	virtual void addSysArchivesToSearchSet(Common::SearchSet &s, int priority);

private:
	uint32 _clock = 1000;
	uint32 _polls = 0;
	bool _silenceLogs;
};

OSystem_NULL::OSystem_NULL(bool silenceLogs) :
	_silenceLogs(silenceLogs) {
	#if defined(__amigaos4__)
		_fsFactory = new AmigaOSFilesystemFactory();
	#elif defined(__MORPHOS__)
		_fsFactory = new MorphOSFilesystemFactory();
	#elif defined(POSIX)
		_fsFactory = new POSIXFilesystemFactory();
	#elif defined(RISCOS)
		_fsFactory = new RISCOSFilesystemFactory();
	#elif defined(WIN32)
		_fsFactory = new WindowsFilesystemFactory();
	#else
		#error Unknown and unsupported FS backend
	#endif
}

OSystem_NULL::~OSystem_NULL() {
}

#if defined(POSIX) && !defined(NULL_DRIVER_USE_FOR_TEST)
static volatile bool intReceived = false;

static sighandler_t last_handler;

void intHandler(int dummy) {
	signal(SIGINT, last_handler);
	intReceived = true;
}
#endif

void OSystem_NULL::initBackend() {
#ifndef NULL_DRIVER_USE_FOR_TEST
#ifdef POSIX
	last_handler = signal(SIGINT, intHandler);
#endif

	_timerManager = new DefaultTimerManager();
	_eventManager = new DefaultEventManager(this);
	_savefileManager = new DefaultSaveFileManager();
	_graphicsManager = g_overlay = new OverlayGraphicsManager();
	_mixerManager = new NullMixerManager();
	// Setup and start mixer
	_mixerManager->init();

	BaseBackend::initBackend();
#endif
}

bool OSystem_NULL::pollEvent(Common::Event &event) {
	((DefaultTimerManager *)getTimerManager())->checkTimers();
	g_script.step(_clock);
	if (g_script.queue.empty())
		return false;
	event = g_script.queue.front();
	g_script.queue.erase(g_script.queue.begin());
	return true;
}

Common::MutexInternal *OSystem_NULL::createMutex() {
	return new NullMutexInternal();
}

uint32 OSystem_NULL::getMillis(bool skipRecord) {
	// A loop that only watches the clock must still see it move
	if (++_polls >= 1000)
		delayMillis(1);
	return _clock;
}

void OSystem_NULL::delayMillis(uint msecs) {
	// Some loops wait "0 ms" for the next video frame; time must pass for them too
	if (!msecs)
		msecs = 1;
	_polls = 0;
	_clock += msecs;
	((NullMixerManager *)_mixerManager)->advance(msecs);
}

void OSystem_NULL::getTimeAndDate(TimeDate &td, bool skipRecord) const {
	td = TimeDate();
	td.tm_mday = 1;
	td.tm_year = 96;
}

#ifndef NULL_DRIVER_USE_FOR_TEST
void OSystem_NULL::quit() {
	exit(0);
}
#endif

void OSystem_NULL::logMessage(LogMessageType::Type type, const char *message) {
	if (_silenceLogs)
		return;

	FILE *output = 0;

	if (type == LogMessageType::kInfo || type == LogMessageType::kDebug)
		output = stdout;
	else
		output = stderr;

	fputs(message, output);
	fflush(output);
}

void OSystem_NULL::addSysArchivesToSearchSet(Common::SearchSet &s, int priority) {
	s.add("test/engine-data", new Common::FSDirectory("test/engine-data", 4), priority);
	s.add("gui/themes", new Common::FSDirectory("gui/themes", 4), priority);
	// Add the current dir as a very last resort (cf. bug #3984).
	// TODO: check if it's really needed
	s.addDirectory(".", ".", priority - 1);
}

OSystem *OSystem_NULL_create(bool silenceLogs) {
	return new OSystem_NULL(silenceLogs);
}

#ifndef NULL_DRIVER_USE_FOR_TEST
int main(int argc, char *argv[]) {
	g_system = OSystem_NULL_create(false);
	assert(g_system);

	// Invoke the actual ScummVM main entry point:
	int res = scummvm_main(argc, argv);
	g_system->destroy();
	return res;
}
#endif

#else /* USE_NULL_DRIVER */

OSystem *OSystem_NULL_create(bool silenceLogs) {
	(void)silenceLogs;
	return NULL;
}

#endif
