-- Execute les tokens d'action generes par Karl (identifiants : SPECIALS dans karl/tokenizer.py).
-- Un token de texte (ou <end>) referme l'action en cours.
-- Timer : <EVERY> chiffres action... : les tokens d'action qui suivent sont executes, memorises (8 max) puis rejoues toutes les N secondes.
library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all;
entity actions is
  generic (TICKS : positive := 100000000);                       -- cycles par seconde
  port (clk : in std_logic; tok : in unsigned(8 downto 0); valid : in std_logic;
        led : out std_logic_vector(15 downto 0);
        show : out std_logic; shape : out unsigned(2 downto 0);      -- 0 etoile 1 cercle 2 carre 3 triangle 4 coeur
        color : out std_logic_vector(2 downto 0);                    -- R V B
        digits : out std_logic_vector(15 downto 0); dig_on : out std_logic_vector(3 downto 0);
        timer_on : out std_logic; period : out unsigned(7 downto 0));
end entity;
architecture rtl of actions is
  type mode_t is (M_NONE, M_ON, M_OFF, M_TOG, M_VGA, M_SEG);
  signal mode : mode_t := M_NONE;
  signal l, d : std_logic_vector(15 downto 0) := (others => '0'); signal don : std_logic_vector(3 downto 0) := "0000";
  signal s : std_logic := '0'; signal sh, sh_n : unsigned(2 downto 0) := "000"; signal c : std_logic_vector(2 downto 0) := "000";
  type rec_t is (R_IDLE, R_PERIOD, R_ACT); signal rec : rec_t := R_IDLE;
  type buf_t is array (0 to 7) of unsigned(5 downto 0); signal buf : buf_t := (others => (others => '0'));
  signal len, ri : natural range 0 to 8 := 0; signal per, sec : unsigned(7 downto 0) := (others => '0'); signal run, due, replay : std_logic := '0';
  signal pre : natural range 0 to TICKS - 1 := 0;
begin
  timer_on <= run; period <= per;
  led <= l; show <= s; shape <= sh; color <= c; digits <= d; dig_on <= don;
  process (clk)
    variable ex : std_logic; variable t : natural range 0 to 511; variable m : std_logic_vector(15 downto 0);
  begin if rising_edge(clk) then
    ex := valid; t := to_integer(tok);
    ---------------------------------------------------------- timer
    if run = '1' then
      if pre = TICKS - 1 then pre <= 0; if sec = per - 1 then sec <= (others => '0'); due <= '1'; else sec <= sec + 1; end if; else pre <= pre + 1; end if;
    end if;
    if valid = '1' then
      case rec is
        when R_IDLE => null;
        when R_PERIOD =>
          if t >= 7 and t <= 16 then per <= resize(per * 10, 8) + to_unsigned(t - 7, 8);
          elsif t >= 3 and t <= 46 and per /= 0 then rec <= R_ACT; buf(0) <= to_unsigned(t, 6); len <= 1;
          else rec <= R_IDLE; end if;
        when R_ACT =>
          if t >= 3 and t <= 46 then if len < 8 then buf(len) <= to_unsigned(t, 6); len <= len + 1; end if;
          else rec <= R_IDLE; run <= '1'; pre <= 0; sec <= (others => '0'); end if;
      end case;
      if t = 41 then rec <= R_PERIOD; per <= (others => '0'); len <= 0; run <= '0'; due <= '0'; end if;
      if t = 43 then rec <= R_IDLE; run <= '0'; due <= '0'; end if;
    elsif replay = '1' then                                      -- un token memorise par cycle, puis fermeture
      ex := '1'; if ri = len then t := 0; replay <= '0'; else t := to_integer(buf(ri)); ri <= ri + 1; end if;
    elsif due = '1' and mode = M_NONE and rec = R_IDLE then replay <= '1'; due <= '0'; ri <= 0;   -- jamais au milieu d'une action en cours
    end if;
    ---------------------------------------------------------- execution
    if ex = '1' then
      m := (others => '0');
      case t is
        when 3 => mode <= M_ON; when 4 => mode <= M_OFF; when 5 => mode <= M_TOG;
        when 6 to 22 =>
          if t = 6 then m := (others => '1'); else m(t - 7) := '1'; end if;
          case mode is
            when M_ON => l <= l or m; when M_OFF => l <= l and not m; when M_TOG => l <= l xor m;
            when M_SEG => if t /= 6 then d <= d(11 downto 0) & std_logic_vector(to_unsigned(t - 7, 4)); don <= don(2 downto 0) & '1'; end if;
            when others => null;
          end case;
        when 23 => mode <= M_VGA;
        when 24 => mode <= M_NONE; s <= '0';
        when 25 to 29 => sh_n <= to_unsigned(t - 25, 3);
        when 30 to 36 =>
          if mode = M_VGA then
            s <= '1'; sh <= sh_n;
            case t is when 30 => c <= "100"; when 31 => c <= "010"; when 32 => c <= "001"; when 33 => c <= "110"; when 34 => c <= "011"; when 35 => c <= "101"; when others => c <= "111"; end case;
          end if;
        when 37 => mode <= M_SEG; don <= "0000";
        when 38 => mode <= M_NONE; don <= "0000";
        when 42 => mode <= M_NONE; l <= std_logic_vector(unsigned(l) + 1);
        when 44 => mode <= M_NONE; l <= std_logic_vector(unsigned(l) - 1);
        when others => mode <= M_NONE;
      end case;
    end if;
  end if; end process;
end architecture;
