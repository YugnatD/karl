-- Unite scalaire partagee : (somme de produits a*b) >> sh, avec arrondi (rnd) puis ecretage. Latence 7 cycles apres last.
library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all;
package su_pkg is
  constant C_S8  : std_logic_vector(2 downto 0) := "000";   -- [-127, 127]
  constant C_S12 : std_logic_vector(2 downto 0) := "001";   -- [-2047, 2047]
  constant C_S16 : std_logic_vector(2 downto 0) := "010";   -- int16
  constant C_U12 : std_logic_vector(2 downto 0) := "011";   -- [0, 4095]
  constant C_U8  : std_logic_vector(2 downto 0) := "100";   -- [0, 255]
  constant C_RAW : std_logic_vector(2 downto 0) := "101";   -- int25
end package;
library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all; use work.su_pkg.all;
entity scalar_unit is
  port (clk : in std_logic; v, first, last, rnd : in std_logic;
        a : in signed(24 downto 0); b : in signed(17 downto 0); sh : in unsigned(5 downto 0); clip : in std_logic_vector(2 downto 0);
        tag : in std_logic_vector(13 downto 0);
        raw : out signed(47 downto 0); raw_v : out std_logic;
        q : out signed(24 downto 0); q_v : out std_logic; q_tag : out std_logic_vector(13 downto 0));
end entity;
architecture rtl of scalar_unit is
  type ctl_t is record v, rnd : std_logic; sh : unsigned(5 downto 0); clip : std_logic_vector(2 downto 0); tag : std_logic_vector(13 downto 0); end record;
  constant C0 : ctl_t := ('0', '0', (others => '0'), (others => '0'), (others => '0'));
  signal c1, c2, c3, c4, c5, c6 : ctl_t := C0;
  signal p, s1, s2, s3 : signed(47 downto 0) := (others => '0');
begin
  u : entity work.dsp_macc port map (clk => clk, valid => v, first => first, a => a, b => b, p => p);
  raw <= p; raw_v <= c3.v;
  process (clk)
    procedure lim(lo, hi : integer) is begin
      if s3 < lo then q <= to_signed(lo, 25); elsif s3 > hi then q <= to_signed(hi, 25); else q <= s3(24 downto 0); end if;
    end procedure;
  begin if rising_edge(clk) then
    c1 <= (v and last, rnd, sh - 1, clip, tag); c2 <= c1; c3 <= c2; c4 <= c3; c5 <= c4; c6 <= c5;
    s1 <= shift_right(p, to_integer(c3.sh(5 downto 3) & "000"));
    s2 <= shift_right(s1, to_integer(c4.sh(2 downto 0)));
    if c5.rnd = '1' then s3 <= shift_right(s2 + 1, 1); else s3 <= shift_right(s2, 1); end if;
    case c6.clip is
      when C_S8 => lim(-127, 127); when C_S12 => lim(-2047, 2047); when C_S16 => lim(-32768, 32767);
      when C_U12 => lim(0, 4095); when C_U8 => lim(0, 255); when others => lim(-16777216, 16777215);
    end case;
    q_v <= c6.v; q_tag <= c6.tag;
  end if; end process;
end architecture;
