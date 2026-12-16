-- Lecture continue de la flash en quad SPI (0xEB, 1-4-4) : SCK = clk/2, un octet tous les 4 clk.
-- L'arret de SCK sert de contre-pression : aucune donnee n'est perdue si m_ready reste a 0.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity qspi_stream is
  port (
    clk     : in  std_logic;
    phase   : in  unsigned(2 downto 0);              -- instant d'echantillonnage, par pas de 5 ns a 100 MHz
    start   : in  std_logic;                         -- impulsion : (re)demarre la lecture a addr
    stop    : in  std_logic;
    addr    : in  unsigned(23 downto 0);
    m_data  : out std_logic_vector(7 downto 0);      -- quartet de poids fort = premier lu
    m_valid : out std_logic;
    m_ready : in  std_logic;
    cs_n    : out std_logic;
    dq      : inout std_logic_vector(3 downto 0));
end entity;

architecture rtl of qspi_stream is
  component STARTUPE2 is
    generic (PROG_USR : string := "FALSE"; SIM_CCLK_FREQ : real := 0.0);
    port (CFGCLK, CFGMCLK, EOS, PREQ : out std_logic;
          CLK, GSR, GTS, KEYCLEARB, PACK, USRCCLKO, USRCCLKTS, USRDONEO, USRDONETS : in std_logic);
  end component;
  component IOBUF is
    port (I, T : in std_logic; O : out std_logic; IO : inout std_logic);
  end component;

  type state_t is (S_BOOT, S_IDLE, S_GAP, S_RUN);
  signal st   : state_t := S_BOOT;
  signal ph   : std_logic := '0';
  signal cyc  : natural range 0 to 20 := 0;
  signal gap  : unsigned(5 downto 0) := (others => '0');
  signal sck  : std_logic := '0';
  signal csn  : std_logic := '1';
  signal dq_o, dq_i, dq_t : std_logic_vector(3 downto 0) := "1111";
  signal a    : std_logic_vector(23 downto 0) := (others => '0');
  signal strobe : std_logic_vector(4 downto 0) := (others => '0');
  signal in_n, in_p, in_n2 : std_logic_vector(3 downto 0) := "0000";
  signal hi   : std_logic_vector(3 downto 0) := "0000";
  signal half : std_logic := '0';
  -- FIFO 32 octets (LUTRAM)
  type mem_t is array (0 to 31) of std_logic_vector(7 downto 0);
  signal mem  : mem_t := (others => (others => '0'));
  signal wp, rp, level : unsigned(5 downto 0) := (others => '0');
  signal flush, empty, full_soon : std_logic := '0';
  constant CMD : std_logic_vector(7 downto 0) := x"EB";
begin
  cs_n  <= csn;
  level <= wp - rp;
  empty <= '1' when wp = rp else '0';
  m_valid <= not empty;
  m_data  <= mem(to_integer(rp(4 downto 0)));

  process (clk)
    variable q : std_logic_vector(3 downto 0);
    variable launch : std_logic;
  begin
    if rising_edge(clk) then
      launch := '0';
      flush  <= '0';
      full_soon <= '0';
      if level >= 24 then full_soon <= '1'; end if;

      case st is
        when S_BOOT | S_GAP =>               -- CS haut ; au boot SCK bat a vide (les 3 premiers USRCCLKO sont ignores)
          csn <= '1'; dq_t <= "1111"; gap <= gap + 1;
          if st = S_BOOT then sck <= gap(0); end if;
          if gap = 63 then
            sck <= '0'; ph <= '0'; cyc <= 0;
            if st = S_BOOT then st <= S_IDLE; else st <= S_RUN; end if;
          end if;
        when S_IDLE => csn <= '1';
        when S_RUN =>
          csn <= '0';
          if ph = '0' then
            if not (cyc = 20 and full_soon = '1') then
              sck <= '0'; ph <= '1';
              dq_t <= "1111";
              if cyc < 8 then dq_t <= "0000"; dq_o <= "110" & CMD(7 - cyc);
              elsif cyc < 14 then dq_t <= "0000"; dq_o <= a(23 downto 20); a <= a(19 downto 0) & "0000";
              elsif cyc < 16 then dq_t <= "0000"; dq_o <= "0000";   -- bits de mode : pas de lecture enchainee
              elsif cyc = 20 then launch := '1';
              end if;
            end if;
          else
            sck <= '1'; ph <= '0';
            if cyc < 20 then cyc <= cyc + 1; end if;
          end if;
      end case;

      -- Capture : une donnee arrive (phase * 5 ns) + 5 ns apres le front descendant emis
      in_p <= dq_i; in_n2 <= in_n;
      strobe <= strobe(3 downto 0) & launch;
      if phase(0) = '1' then q := in_p; else q := in_n2; end if;   -- front descendant = 5 ns plus tot
      if strobe(to_integer(phase(2 downto 1)) + 1) = '1' then
        half <= not half;
        if half = '0' then hi <= q;
        else mem(to_integer(wp(4 downto 0))) <= hi & q; wp <= wp + 1; end if;
      end if;
      if m_ready = '1' and empty = '0' then rp <= rp + 1; end if;

      if stop = '1' or start = '1' then
        csn <= '1'; sck <= '0'; strobe <= (others => '0'); half <= '0'; wp <= (others => '0'); rp <= (others => '0');
        gap <= (others => '0'); a <= std_logic_vector(addr); dq_t <= "1111";
        if start = '1' then st <= S_GAP; else st <= S_IDLE; end if;
      end if;
    end if;
  end process;

  process (clk) begin
    if falling_edge(clk) then in_n <= dq_i; end if;
  end process;

  g_dq : for i in 0 to 3 generate
    u : IOBUF port map (I => dq_o(i), T => dq_t(i), O => dq_i(i), IO => dq(i));
  end generate;
  u_startup : STARTUPE2
    generic map (PROG_USR => "FALSE", SIM_CCLK_FREQ => 0.0)
    port map (CFGCLK => open, CFGMCLK => open, EOS => open, PREQ => open,
              CLK => '0', GSR => '0', GTS => '0', KEYCLEARB => '1', PACK => '0',
              USRCCLKO => sck, USRCCLKTS => '0', USRDONEO => '1', USRDONETS => '1');
end architecture;
