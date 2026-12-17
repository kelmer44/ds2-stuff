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
#include "engines/darkseed2/events.h"
#include "engines/darkseed2/graphics.h"
#include "engines/darkseed2/room.h"
#include "engines/darkseed2/mike.h"
#include "engines/darkseed2/movie.h"
#include "engines/darkseed2/talk.h"
#include "engines/darkseed2/inter.h"
#include "engines/darkseed2/conversationbox.h"
#include "engines/darkseed2/roomconfig.h"
#undef private
#undef protected

namespace {

struct Script {
	std::vector<std::string> lines;
	std::vector<Common::Event> queue;
	size_t next = 0;
	uint32 waitUntil = 0;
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

	void film(DarkSeed2::DarkSeed2Engine &vm, uint32 clock, const char *event) {
		const ::Graphics::Surface &s = vm._graphics->_screen.getPaletted();
		const byte *pal = vm._graphics->_gamePalette.get();
		uint32 h = 2166136261u;
		for (int i = 0; i < 768; i++)
			h = (h ^ pal[i]) * 16777619u;
		const byte *px = (const byte *)s.getPixels();
		for (int i = 0; i < s.w * s.h; i++)
			h = (h ^ px[i]) * 16777619u;
		if (h == filmHash && !event[0])
			return;
		filmHash = h;
		filmCount++;
		fprintf(filmLog, "%d %u %08x %s T0=%d T1=%d T2=%d M=%d MV=%d MS=%d\n", filmCount, clock, h, event,
		        (int)vm._variables->get("SysTalking0"), (int)vm._variables->get("SysTalking1"),
		        (int)vm._variables->get("SysTalking2"), (int)vm._variables->get("ShowMike"), (int)vm._mike->_visible, (int)!vm._mike->_spriteRef.empty);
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
		        "\"facing\": %d, \"cursor\": %d, \"values\": {", label, clock,
		        escape(vm._graphics->getRoom().getName()).c_str(), (int)x, (int)y, (int)vm._mike->getDirection(),
		        (int)vm._events->_cursorMode);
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

	void step(uint32 clock) {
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
		if (filmLog && vm && vm->_graphics) {
			film(*vm, clock, "");
		}
		if (clock < waitUntil || !vm || !vm->_events || vm->_events->_state == DarkSeed2::Events::kStateStarted)
			return;
		if (next >= lines.size())
			finish(0);

		const std::string &line = lines[next];
		char cmd[32] = "", arg[64] = "";
		int a = 0, b = 0;
		sscanf(line.c_str(), "%31s %d %d", cmd, &a, &b);
		sscanf(line.c_str(), "%*s %63s", arg);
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
		} else if (c == "configs") {
			// The room's sprite configs: animation, conditions, running, and the first frames
			for (Common::List<DarkSeed2::RoomConfig *>::iterator it = vm->_roomConfMan->_configs.begin();
			     it != vm->_roomConfMan->_configs.end(); ++it) {
				DarkSeed2::RoomConfig *rc = *it;
				std::string conds;
				for (Common::List<Common::String>::iterator c2 = rc->_conditions.begin(); c2 != rc->_conditions.end(); ++c2)
					conds += std::string("[") + c2->c_str() + "] ";
				std::string extra;
				if (rc->getType() == DarkSeed2::RoomConfig::kTypeSprite) {
					DarkSeed2::RoomConfigSprite *sp = static_cast<DarkSeed2::RoomConfigSprite *>(rc);
					extra = std::string(" anim=") + sp->_anim.c_str() + " loop=" + sp->_loopCond.c_str() +
					        " status0=" + std::to_string(sp->_status[0]) + " frames=" + std::to_string(sp->_frames.size()) + " idx=" + std::to_string(sp->_spriteIDX);
				}
				fprintf(out, "{\"label\": \"%s\", \"config\": \"type %d running %d cond %s%s\"}\n", arg, (int)rc->getType(),
				        (int)rc->isRunning(), escape(conds.c_str()).c_str(), escape(extra.c_str()).c_str());
			}
			fflush(out);
			next++;
		} else if (c == "dump") {
			dump(*vm, arg, clock);
			next++;
		} else if (c == "move") {
			push(Common::EVENT_MOUSEMOVE, a, b);
			waitUntil = clock + 500;
			next++;
		} else if (c == "shot") {
			// The composed screen as colour indices, with its palette
			const ::Graphics::Surface &s = vm->_graphics->_screen.getPaletted();
			FILE *f = fopen(arg, "wb");
			fprintf(f, "%d %d\n", s.w, s.h);
			fwrite(vm->_graphics->_gamePalette.get(), 1, 768, f);
			fwrite(s.getPixels(), 1, s.w * s.h, f);
			fclose(f);
			next++;
		} else if (c == "key") {
			Common::Event e;
			e.type = Common::EVENT_KEYDOWN;
			e.kbd = Common::KeyState((Common::KeyCode)arg[0], arg[0]);
			queue.push_back(e);
			waitUntil = clock + 500;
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
	_graphicsManager = new NullGraphicsManager();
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
