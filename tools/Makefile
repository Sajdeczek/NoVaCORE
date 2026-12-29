CC ?= cc
CFLAGS ?= -std=c99 -Wall -Wextra -Werror -pedantic -O2
ROOT := ..

.PHONY: all clean
all: profilectl

profilectl: profilectl.c \
	$(ROOT)/app/source/core/game_profile.c \
	$(ROOT)/app/source/core/profile_store.c \
	$(ROOT)/app/source/storage/profile_fs.c
	$(CC) $(CFLAGS) -I$(ROOT)/app/include profilectl.c \
		$(ROOT)/app/source/core/game_profile.c \
		$(ROOT)/app/source/core/profile_store.c \
		$(ROOT)/app/source/storage/profile_fs.c -o $@

clean:
	rm -f profilectl
