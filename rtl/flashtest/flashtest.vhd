-- Relit toute la flash pour chacune des 8 phases ; envoie "P<phase> C<crc32> T<clk>" par UART.
-- Passe impaire : contre-pression pseudo-aleatoire, le CRC doit rester identique.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity flashtest is
  generic (NBYTES : positive := 4194304; BAUD_DIV : positive := 868);
  port (clk : in std_logic; uart_tx : out std_logic; led : out std_logic_vector(15 downto 0);
        qspi_cs_n : out std_logic; qspi_dq : inout std_logic_vector(3 downto 0));
end entity;
architecture rtl of flashtest is
  type st_t is (S_WAIT, S_START, S_READ, S_SEND);
  signal st : st_t := S_WAIT;
  signal run : unsigned(3 downto 0) := (others => '0');
  signal phase : unsigned(2 downto 0) := (others => '0');
  signal start, stop, valid, ready, throttle : std_logic := '0';
  signal data : std_logic_vector(7 downto 0);
  signal n : natural range 0 to NBYTES := 0;
  signal t : unsigned(31 downto 0) := (others => '0');
  signal crc : std_logic_vector(31 downto 0) := (others => '1');
  signal w : unsigned(7 downto 0) := (others => '0');
  signal lfsr : std_logic_vector(15 downto 0) := x"ACE1";
  signal msg : std_logic_vector(83 downto 0) := (others => '0');
  signal i : natural range 0 to 23 := 0;
  signal tv, tr : std_logic := '0';
  signal td : std_logic_vector(7 downto 0) := (others => '0');
  function crc8(c : std_logic_vector(31 downto 0); d : std_logic_vector(7 downto 0)) return std_logic_vector is
    variable r : std_logic_vector(31 downto 0) := c; variable b : std_logic;
  begin
    for k in 0 to 7 loop
      b := r(0) xor d(k); r := '0' & r(31 downto 1);
      if b = '1' then r := r xor x"EDB88320"; end if;
    end loop;
    return r;
  end function;
  function hex(x : std_logic_vector(3 downto 0)) return std_logic_vector is
    variable u : unsigned(7 downto 0) := resize(unsigned(x), 8);
  begin
    if u < 10 then return std_logic_vector(u + 48); else return std_logic_vector(u + 55); end if;
  end function;
begin
  u_q : entity work.qspi_stream port map (clk => clk, phase => phase, start => start, stop => stop, addr => x"000000",
    m_data => data, m_valid => valid, m_ready => ready, cs_n => qspi_cs_n, dq => qspi_dq);
  u_t : entity work.uart_tx generic map (DIV => BAUD_DIV) port map (clk => clk, data => td, valid => tv, ready => tr, tx => uart_tx);
  phase <= run(3 downto 1);
  ready <= '1' when st = S_READ and (throttle = '0' or lfsr(2 downto 0) = "000") else '0';
  led <= std_logic_vector(run) & crc(11 downto 0);
  process (clk) begin
    if rising_edge(clk) then
      start <= '0'; stop <= '0'; tv <= '0';
      lfsr <= lfsr(14 downto 0) & (lfsr(15) xor lfsr(13) xor lfsr(12) xor lfsr(10));
      case st is
        when S_WAIT => w <= w + 1; if w = 255 then st <= S_START; end if;
        when S_START => start <= '1'; n <= 0; t <= (others => '0'); crc <= (others => '1'); throttle <= run(0); i <= 0; st <= S_READ;
        when S_READ =>
          t <= t + 1;
          if start = '0' and valid = '1' and ready = '1' then
            crc <= crc8(crc, data); n <= n + 1;
            if n = NBYTES - 1 then st <= S_SEND; stop <= '1'; end if;
          end if;
        when S_SEND =>
          if i = 0 then msg <= '0' & std_logic_vector(run(3 downto 1)) & "000" & run(0) & x"A" & (not crc) & x"B" & std_logic_vector(t) & "0000"; i <= 1;
          elsif tr = '1' and tv = '0' then
            tv <= '1'; i <= i + 1; msg <= msg(79 downto 0) & x"0"; td <= hex(msg(83 downto 80));
            if i = 3 or i = 12 then td <= x"20"; end if;
            if i = 21 then td <= x"0A"; end if;
            if i = 22 then tv <= '0'; run <= run + 1; w <= (others => '0'); st <= S_WAIT; end if;
          end if;
      end case;
    end if;
  end process;
end architecture;
